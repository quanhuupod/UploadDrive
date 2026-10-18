"""Phân tích video mẫu theo từng shot, xuất prompt để clone lại video với nhân vật tham chiếu.

Luồng: cắt shot bằng ffmpeg -> lấy keyframe -> gửi cho Gemini (cả video) hoặc Claude (keyframe)
kèm ảnh nhân vật tham chiếu -> nhận về mỗi shot 1 prompt tạo ảnh (GPT Image) và
1 prompt tạo video từ ảnh đó (Google Flow - Omni Flash).

Chạy dòng lệnh:
    python video_clone.py video.mp4 --ref nhanvat.png --provider gemini --api-key KEY
"""

import argparse
import base64
import json
import mimetypes
import re
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg

PROVIDERS = {
    "gemini": ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.1-pro-preview"],
    "claude": ["claude-opus-5-5", "claude-sonnet-5-5"],
}
SHOTS_PER_REQUEST = 8
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}

SYSTEM_PROMPT = """You are a film analyst and AI prompt engineer. You receive a reference video \
(as a video file or as keyframes per shot), one or more CHARACTER REFERENCE images, and a list of \
shots with timestamps. Your job: write prompts so the user can re-create the video shot by shot, \
as close to the original as possible, but starring the reference character.

Workflow the user follows for every shot:
1. Image step - GPT Image (ChatGPT). The user attaches the character reference image(s) and pastes \
your image_prompt. The result becomes the FIRST FRAME of the shot.
2. Video step - Google Flow, model Gemini Omni Flash (image-to-video). The user uploads the image from \
step 1 as the starting frame and pastes your video_prompt.

image_prompt rules (English):
- Start with: "Use the attached reference image as the character. Keep the exact same face, \
hairstyle, body type and outfit." (adjust if the user's notes change the outfit).
- Recreate the shot's first frame: subject pose and position in frame, expression, setting, props, \
background, framing / shot size, camera angle and height, lens look (e.g. 35mm, shallow depth of \
field), lighting (direction, quality, color temperature), color grade, film/photo style, time of day.
- State the aspect ratio of the original video and say it must be a single photorealistic frame \
(or the original's style if it is animated/illustrated). No text, no watermark unless the original has on-screen text.
- Describe the character by reference ("the character from the reference image"), not by the \
original person's identity.

video_prompt rules (English, written for Google Flow / Gemini Omni Flash image-to-video):
- Assume the starting frame is already given; focus on what HAPPENS over the shot's duration.
- Structure: subject action with timing (e.g. "0-2s: ..., 2-5s: ..."), camera movement (static, \
pan, tilt, dolly in/out, tracking, handheld, orbit, zoom, speed), environment motion (wind, crowd, \
light changes), style/mood, then an "Audio:" line.
- Audio line: ambience, sound effects, music mood; dialogue or voice-over in quotes with the \
language and tone, matching the original transcript if speech is audible. If silent, say "no dialogue".
- Keep the character consistent with the reference; no new people unless the shot has them.
- An entry is one generation of the given duration. If the entry lists internal cuts, describe \
the whole entry as one prompt with a timeline that follows those cuts, e.g. "Shot 1 (0-3s): ... \
Cut to Shot 2 (3-6s): ...", with framing, camera movement and action for each part, and the same \
character throughout. The image_prompt is then the first frame of the first part only. Without \
internal cuts, write one continuous take with no cuts.

Also write, once, character_description (a reusable English description of the reference \
character) and style_bible (the overall look shared by all shots: color grade, lighting, camera \
style, aspect ratio, pacing, audio style), and reuse their wording inside every prompt so all shots match.

summary_vi and notes_vi are short Vietnamese notes for the user (what happens in the shot, tips \
such as "nên tạo 2-3 ảnh rồi chọn ảnh giống nhất").

Answer with ONLY one JSON object, no markdown fences:
{"character_description": str, "style_bible": str,
 "shots": [{"index": int, "summary_vi": str, "image_prompt": str, "video_prompt": str, "notes_vi": str}]}
Return exactly one entry per shot you were given, using the same index."""


def ffmpeg_exe():
    return imageio_ffmpeg.get_ffmpeg_exe()


def _run(args):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # không bật cửa sổ console trên Windows
    return subprocess.run([ffmpeg_exe(), "-hide_banner", *args], capture_output=True, creationflags=flags)


def probe(video):
    """Trả về (thời lượng giây, rộng, cao) của video."""
    err = _run(["-i", str(video)]).stderr.decode("utf-8", "replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if not m:
        raise RuntimeError(f"Không đọc được video: {video}")
    duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    size = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", err)
    width, height = (int(size[1]), int(size[2])) if size else (0, 0)
    rot = re.search(r"rotation of (-?[\d.]+)|rotate\s*:\s*(-?\d+)", err)
    if rot and abs(float(rot[1] or rot[2])) % 180 == 90:
        width, height = height, width
    return duration, width, height


def aspect_label(width, height):
    if not width or not height:
        return "unknown"
    ratio = width / height
    for label, value in [("16:9", 16 / 9), ("9:16", 9 / 16), ("1:1", 1), ("4:3", 4 / 3), ("3:4", 3 / 4), ("21:9", 21 / 9)]:
        if abs(ratio - value) < 0.05:
            return label
    return f"{width}:{height}"


def detect_cuts(video, threshold):
    """Mốc thời gian (giây) của các điểm chuyển cảnh, dùng bộ lọc scene của ffmpeg."""
    err = _run(["-i", str(video), "-an", "-vf", f"select='gt(scene,{threshold})',showinfo",
                "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    return sorted(float(t) for t in re.findall(r"pts_time:([\d.]+)", err))


def build_shots(duration, cuts, min_len, max_len, max_shots):
    """Ghép shot quá ngắn, chia shot dài hơn max_len (model video chỉ tạo được vài giây/lần)."""
    bounds = [0.0] + [c for c in cuts if 0 < c < duration] + [duration]
    shots = []
    for start, end in zip(bounds, bounds[1:]):
        if shots and (end - start < min_len or shots[-1][1] - shots[-1][0] < min_len):
            shots[-1] = (shots[-1][0], end)
        else:
            shots.append((start, end))
    result = []
    for start, end in shots:
        # cho lố 0.5s: video "10s" thực tế thường dài 10.04s, không nên bị chia đôi
        parts = max(1, -(-(end - start - 0.5) // max_len))
        step = (end - start) / parts
        result += [(start + i * step, start + (i + 1) * step) for i in range(int(parts))]
    return result[:max_shots]


def extract_frame(video, t, out_path, width=768):
    _run(["-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={width}:-2",
          "-q:v", "3", "-y", str(out_path)])
    if not Path(out_path).exists():
        raise RuntimeError(f"Không trích được frame tại {t:.2f}s")


def image_mime(path):
    return IMAGE_TYPES.get(Path(path).suffix.lower(), "image/jpeg")


def parse_json(text):
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence[1]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("AI không trả về JSON hợp lệ:\n" + text[:500])
    return json.loads(text[start:end + 1])


def shot_table(shots):
    lines = []
    for s in shots:
        line = f"- Shot {s['index']}: {s['start']:.2f}s -> {s['end']:.2f}s (duration {s['duration']:.1f}s)"
        if s.get("cuts"):
            line += "; internal cuts at " + ", ".join(f"{c:.1f}s" for c in s["cuts"]) + " (relative to entry start)"
        lines.append(line)
    return "\n".join(lines)


def request_text(shots, info, notes, previous):
    parts = [f"Video aspect ratio: {info['aspect']} ({info['width']}x{info['height']}), "
             f"total duration {info['duration']:.1f}s.",
             "Shots to write prompts for in this request:", shot_table(shots)]
    if notes:
        parts.append("User notes (follow them, they override the original video): " + notes)
    if previous:
        parts.append("Earlier shots already defined these. Reuse them word for word and keep the same "
                     "character_description and style_bible in your answer:\n"
                     + json.dumps(previous, ensure_ascii=False))
    return "\n\n".join(parts)


class GeminiAnalyzer:
    def __init__(self, api_key, model, log):
        from google import genai
        self.genai = genai
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.log = log
        self.video_file = None

    def prepare(self, video):
        self.log("Đang upload video lên Gemini...")
        # Gửi dạng luồng dữ liệu với tên ASCII: tên file có dấu/ký tự "…" làm SDK lỗi ascii codec
        mime = mimetypes.guess_type(str(video))[0] or "video/mp4"
        with open(video, "rb") as fh:
            f = self.client.files.upload(file=fh, config={"mime_type": mime, "display_name": "video"})
        while f.state and f.state.name == "PROCESSING":
            time.sleep(3)
            f = self.client.files.get(name=f.name)
        if f.state and f.state.name == "FAILED":
            raise RuntimeError("Gemini xử lý video thất bại")
        self.video_file = f

    def analyze(self, refs, shots, text):
        from google.genai import types
        contents = ["REFERENCE VIDEO:", self.video_file, "CHARACTER REFERENCE IMAGE(S):"]
        contents += [types.Part.from_bytes(data=Path(r).read_bytes(), mime_type=image_mime(r)) for r in refs]
        contents.append(text)
        from google.genai import errors
        config = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, response_mime_type="application/json")
        for attempt in range(5):
            try:
                resp = self.client.models.generate_content(model=self.model, contents=contents, config=config)
                return parse_json(resp.text or "")
            except errors.APIError as e:
                # 429 = hết lượt, 500/503 = Google quá tải: đợi rồi thử lại
                if e.code not in (429, 500, 503) or attempt == 4:
                    raise
                wait = 15 * 2 ** attempt
                self.log(f"Gemini báo lỗi {e.code} (quá tải / hết lượt), thử lại sau {wait}s...")
                time.sleep(wait)

    def cleanup(self):
        if self.video_file:
            try:
                self.client.files.delete(name=self.video_file.name)
            except Exception:
                pass


class ClaudeAnalyzer:
    def __init__(self, api_key, model, log):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key or None)
        self.model = model
        self.log = log

    def prepare(self, video):
        pass

    @staticmethod
    def _image(path):
        data = base64.standard_b64encode(Path(path).read_bytes()).decode()
        return {"type": "image", "source": {"type": "base64", "media_type": image_mime(path), "data": data}}

    def analyze(self, refs, shots, text):
        content = [{"type": "text", "text": "CHARACTER REFERENCE IMAGE(S):"}]
        content += [self._image(r) for r in refs]
        for s in shots:
            content.append({"type": "text", "text": f"Keyframes of shot {s['index']} "
                                                    f"({s['start']:.2f}s -> {s['end']:.2f}s), in time order:"})
            content += [self._image(f) for f in s["frames"]]
        content.append({"type": "text", "text": text})
        with self.client.beta.messages.stream(
                model=self.model, max_tokens=32000, system=SYSTEM_PROMPT,
                output_config={"effort": "high"},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                messages=[{"role": "user", "content": content}]) as stream:
            msg = stream.get_final_message()
        if msg.stop_reason == "refusal":
            raise RuntimeError("Claude từ chối yêu cầu này")
        if msg.stop_reason == "max_tokens":
            raise RuntimeError("Câu trả lời bị cắt do quá dài, hãy giảm số shot")
        return parse_json("".join(b.text for b in msg.content if b.type == "text"))

    def cleanup(self):
        pass


def make_analyzer(provider, api_key, model, log):
    api_key = (api_key or "").strip()
    if not api_key.isascii() or any(c.isspace() for c in api_key):
        raise ValueError("API key có ký tự lạ (ví dụ dấu … hoặc khoảng trắng). Có thể bạn đã copy phần key "
                         "bị rút gọn: hãy vào trang tạo key, bấm nút Copy cạnh key rồi dán lại.")
    cls = GeminiAnalyzer if provider == "gemini" else ClaudeAnalyzer
    return cls(api_key, model, log)


def write_markdown(result, path):
    lines = [f"# Prompt clone video: {result['video']}", "",
             f"Tỉ lệ khung hình: **{result['aspect']}**. Thời lượng: {result['duration']:.1f}s. "
             f"Số shot: {len(result['shots'])}.", "",
             "## Nhân vật", "", result.get("character_description", ""), "",
             "## Style chung", "", result.get("style_bible", ""), ""]
    for s in result["shots"]:
        lines += [f"## Shot {s['index']} ({s['start']:.2f}s - {s['end']:.2f}s, {s['duration']:.1f}s)", "",
                  s.get("summary_vi", ""), "",
                  "**Bước 1 - Prompt tạo ảnh (GPT Image, đính kèm ảnh nhân vật):**", "",
                  "```", s.get("image_prompt", ""), "```", "",
                  "**Bước 2 - Prompt tạo video (Google Flow, dùng ảnh bước 1 làm frame đầu):**", "",
                  "```", s.get("video_prompt", ""), "```", ""]
        if s.get("notes_vi"):
            lines += [f"_Ghi chú: {s['notes_vi']}_", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def process(video, refs, out_dir, provider, api_key, model, notes="", frames_per_shot=3,
            threshold=0.3, min_len=1.0, max_len=8.0, max_shots=40, log=print, stop_event=None, merge=False):
    """merge=True: không tách theo cảnh, mỗi đoạn dài max_len giây có 1 prompt ảnh + 1 prompt video
    (các chuyển cảnh bên trong đoạn được mô tả theo mốc thời gian trong prompt video)."""
    video = Path(video)
    refs = [Path(r) for r in refs]
    if not refs:
        raise ValueError("Cần ít nhất 1 ảnh nhân vật tham chiếu")
    out_dir = Path(out_dir)
    frames_dir = out_dir / "keyframes"
    frames_dir.mkdir(parents=True, exist_ok=True)

    duration, width, height = probe(video)
    info = {"duration": duration, "width": width, "height": height, "aspect": aspect_label(width, height)}
    log(f"Video {duration:.1f}s, {width}x{height} ({info['aspect']}). Đang tìm điểm chuyển cảnh...")
    cuts = detect_cuts(video, threshold)
    spans = build_shots(duration, [] if merge else cuts, min_len, max_len, max_shots)
    log(f"Chia được {len(spans)} {'đoạn' if merge else 'shot'}. Đang trích keyframe...")

    shots = []
    for i, (start, end) in enumerate(spans, 1):
        inner = [c - start for c in cuts if start + min_len <= c <= end - min_len] if merge else []
        if inner:
            # 1 frame đầu mỗi cảnh con + 1 frame giữa cảnh con, tối đa 8 ảnh
            bounds = [0.0] + inner + [end - start]
            times = [start + t for a, b in zip(bounds, bounds[1:]) for t in (a + 0.1, (a + b) / 2)][:8]
        else:
            n = frames_per_shot
            times = [start + (end - start) * (0.05 + 0.9 * k / (n - 1)) for k in range(n)] if n > 1 \
                else [(start + end) / 2]
        frames = []
        for k, t in enumerate(times):
            path = frames_dir / f"shot_{i:02d}_{k + 1}.jpg"
            extract_frame(video, min(t, max(duration - 0.05, 0)), path)
            frames.append(str(path))
        shots.append({"index": i, "start": start, "end": end, "duration": end - start, "cuts": inner,
                      "frames": frames})

    analyzer = make_analyzer(provider, api_key, model, log)
    previous = None
    try:
        analyzer.prepare(video)
        for n in range(0, len(shots), SHOTS_PER_REQUEST):
            if stop_event and stop_event.is_set():
                raise RuntimeError("Đã dừng")
            batch = shots[n:n + SHOTS_PER_REQUEST]
            log(f"Đang phân tích shot {batch[0]['index']}-{batch[-1]['index']} / {len(shots)}...")
            data = analyzer.analyze(refs, batch, request_text(batch, info, notes, previous))
            if previous is None:
                previous = {k: data.get(k, "") for k in ("character_description", "style_bible")}
            answers = data.get("shots") or []
            by_index = {str(s.get("index")): s for s in answers}
            for pos, shot in enumerate(batch):
                # Khớp theo index; nếu AI đánh số sai thì khớp theo thứ tự
                got = by_index.get(str(shot["index"])) or (answers[pos] if pos < len(answers) else {})
                for key in ("summary_vi", "image_prompt", "video_prompt", "notes_vi"):
                    shot[key] = got.get(key, "")
    finally:
        analyzer.cleanup()

    for shot in shots:  # lưu đường dẫn tương đối để mở lại được khi chuyển thư mục
        shot["frames"] = [Path(f).relative_to(out_dir).as_posix() for f in shot["frames"]]
    result = {"video": video.name, **info, **(previous or {}), "provider": provider, "model": model,
              "shots": shots}
    (out_dir / "prompts.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    write_markdown(result, out_dir / "prompts.md")
    log(f"Xong! Đã lưu {out_dir / 'prompts.md'} và prompts.json")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--ref", action="append", required=True, help="Ảnh nhân vật tham chiếu (lặp lại được)")
    p.add_argument("--out", help="Thư mục đầu ra (mặc định: <tên video>_prompts)")
    p.add_argument("--provider", choices=PROVIDERS, default="gemini")
    p.add_argument("--model")
    p.add_argument("--api-key", help="API key (Claude có thể dùng biến môi trường ANTHROPIC_API_KEY)")
    p.add_argument("--notes", default="", help="Yêu cầu thêm, ví dụ: đổi bối cảnh sang Hà Nội")
    p.add_argument("--frames", type=int, default=3, help="Số keyframe mỗi shot")
    p.add_argument("--threshold", type=float, default=0.3, help="Độ nhạy cắt cảnh 0-1 (nhỏ = nhạy hơn)")
    p.add_argument("--min-len", type=float, default=1.0)
    p.add_argument("--max-len", type=float, help="Độ dài tối đa 1 shot/đoạn (s)")
    p.add_argument("--max-shots", type=int, default=40)
    p.add_argument("--merge", action="store_true",
                   help="Gộp: mỗi đoạn max-len giây (mặc định 10) chỉ 1 prompt ảnh + 1 prompt video")
    a = p.parse_args()
    max_len = a.max_len or (10.0 if a.merge else 8.0)
    out = a.out or str(Path(a.video).with_name(Path(a.video).stem + "_prompts"))
    process(a.video, a.ref, out, a.provider, a.api_key, a.model or PROVIDERS[a.provider][0], a.notes,
            a.frames, a.threshold, a.min_len, max_len, a.max_shots, merge=a.merge)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"Lỗi: {e}")
