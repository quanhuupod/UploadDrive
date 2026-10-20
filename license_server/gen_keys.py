"""Tạo cặp khoá Ed25519 cho máy chủ giấy phép (chạy 1 lần).

- SIGNING_KEY (bí mật): đặt lên Cloudflare bằng `npx wrangler secret put SIGNING_KEY`.
- PUBLIC_KEY: dán vào flow_video/license.json trước khi build exe.
Mất SIGNING_KEY thì phải tạo cặp mới và build lại exe; lộ nó thì ai cũng tự ký được giấy phép.
"""

import base64
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

key = Ed25519PrivateKey.generate()
private = key.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
signing, public_b64 = base64.b64encode(private).decode(), base64.b64encode(public).decode()
# Lưu ra file để nạp lên Cloudflare bằng `type signing_key.txt | npx wrangler secret put SIGNING_KEY`
# (ô nhập của wrangler che ký tự, dán vào đó trên cmd Windows hay bị rỗng).
Path("signing_key.txt").write_text(signing, encoding="ascii")
Path("public_key.txt").write_text(public_b64, encoding="ascii")
print("SIGNING_KEY (bí mật, chỉ đưa lên Cloudflare) - đã lưu vào signing_key.txt:")
print(signing)
print()
print("PUBLIC_KEY (dán vào flow_video/license.json) - đã lưu vào public_key.txt:")
print(public_b64)
print()
print("Nạp SIGNING_KEY lên Cloudflare:  type signing_key.txt | npx wrangler secret put SIGNING_KEY")
