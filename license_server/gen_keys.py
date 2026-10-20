"""Tạo cặp khoá Ed25519 cho máy chủ giấy phép (chạy 1 lần).

- SIGNING_KEY (bí mật): đặt lên Cloudflare bằng `npx wrangler secret put SIGNING_KEY`.
- PUBLIC_KEY: dán vào flow_video/license.json trước khi build exe.
Mất SIGNING_KEY thì phải tạo cặp mới và build lại exe; lộ nó thì ai cũng tự ký được giấy phép.
"""

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

key = Ed25519PrivateKey.generate()
private = key.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
print("SIGNING_KEY (bí mật, chỉ đưa lên Cloudflare):")
print(base64.b64encode(private).decode())
print()
print("PUBLIC_KEY (dán vào flow_video/license.json):")
print(base64.b64encode(public).decode())
