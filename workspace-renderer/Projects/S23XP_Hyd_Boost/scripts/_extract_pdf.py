import sys
import pdfplumber

outpath = sys.argv[2]
with pdfplumber.open(sys.argv[1]) as pdf:
    with open(outpath, 'w', encoding='utf-8') as f:
        for i, page in enumerate(pdf.pages[:4]):
            text = page.extract_text()
            if text:
                f.write(f"--- Page {i+1} ---\n")
                f.write(text[:3000])
                f.write("\n\n")
