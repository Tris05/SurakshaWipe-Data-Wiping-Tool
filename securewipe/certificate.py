# ui/certificate.py
import json, base64, datetime, os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from fpdf import FPDF

def sign_report(report: dict, private_key_pem: bytes, password: bytes = None) -> bytes:
    data = json.dumps(report, sort_keys=True).encode("utf-8")
    digest = hashes.Hash(hashes.SHA256()); digest.update(data); hashed = digest.finalize()
    priv = serialization.load_pem_private_key(private_key_pem, password=password)
    signature = priv.sign(hashed, padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH), hashes.SHA256())
    return signature

def create_certificate_files(report: dict, private_key_pem: bytes, json_out="wipe_report.json", pdf_out="wipe_certificate.pdf"):
    report["signed_at"] = datetime.datetime.utcnow().isoformat() + "Z"
    signature = sign_report(report, private_key_pem)
    b64sig = base64.b64encode(signature).decode("ascii")
    out = dict(report)
    out["signature"] = b64sig
    with open(json_out, "w") as f:
        json.dump(out, f, indent=2)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, "Secure Wipe Certificate", ln=True)
    pdf.ln(4)
    for k, v in report.items():
        pdf.multi_cell(0, 7, f"{k}: {v}")
    pdf.ln(4)
    pdf.multi_cell(0, 7, "Signature (base64):")
    pdf.multi_cell(0, 6, b64sig)
    pdf.output(pdf_out)
    return json_out, pdf_out
