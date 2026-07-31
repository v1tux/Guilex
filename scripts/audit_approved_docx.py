#!/usr/bin/env python3
"""Auditoria dos cinco DOCX aprovados (quando disponíveis).

Uso (em ambiente autorizado, NUNCA commitando os arquivos):
    python scripts/audit_approved_docx.py /caminho/para/modelos/

1. Confere SHA-256 contra os hashes de referência;
2. Extrai métricas de layout (margens, fontes, cabeçalho/rodapé) SEM copiar
   fatos de clientes — o relatório é redigido;
3. Gera templates/manis/letterhead_metrics.json para construção do template
   canônico (a aprovação visual continua sendo de Guilherme).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

REFERENCE_HASHES = {
    "aukai": "2f86a5425ae6de5f24de3e83b905e41fcf6f161aaf5c0cd85d80a45e90eff2b7",
    "bem_vivasaude": "eab3dc29fb87fcff7a3e2944d091175564a5d1898514dd8493d87cfbdd84877e",
    "donatta_pizzaria": "efbfd8103a3c9b1029ad70df1bce205bf09dcfb381d1a06b0f5a6a18d33ab6c3",
    "olhar_digital_35": "d35c24d4fdbf23baa1972b9768449681375f45b760e13da78f7bebe91de7bbce",
    "sellerhouse": "1eb4e42a3e063ba970964c5a9e25705774d13f38a8c56a749b4e945c2546f282",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    src = Path(sys.argv[1])
    if src.resolve().is_relative_to(REPO):
        print("ERRO: os modelos reais não podem estar dentro do repositório. "
              "Aponte para uma pasta externa (Drive montado/local).")
        return 1
    docx_files = sorted(src.glob("*.docx"))
    if len(docx_files) != 5:
        print(f"Esperados 5 DOCX; encontrados {len(docx_files)}.")
        return 1

    from docx import Document
    from docx.shared import EMU_PER_CM  # type: ignore[attr-defined]

    matched, metrics = [], []
    ref_values = set(REFERENCE_HASHES.values())
    for f in docx_files:
        digest = sha256(f)
        ok = digest in ref_values
        matched.append(ok)
        # log redigido: sem nome de cliente, só índice e hash truncado
        print(f"modelo#{len(matched)}: hash {digest[:12]}… "
              f"{'CONFERE' if ok else 'NAO CONFERE com a referência'}")
        doc = Document(str(f))
        sec = doc.sections[0]
        metrics.append({
            "top_margin_cm": round(sec.top_margin / EMU_PER_CM, 2),
            "bottom_margin_cm": round(sec.bottom_margin / EMU_PER_CM, 2),
            "left_margin_cm": round(sec.left_margin / EMU_PER_CM, 2),
            "right_margin_cm": round(sec.right_margin / EMU_PER_CM, 2),
            "header_distance_cm": round(sec.header_distance / EMU_PER_CM, 2),
            "footer_distance_cm": round(sec.footer_distance / EMU_PER_CM, 2),
            "normal_font": doc.styles["Normal"].font.name,
            "normal_size_pt": (doc.styles["Normal"].font.size.pt
                               if doc.styles["Normal"].font.size else None),
            "header_has_image": any(
                sec.header.part.related_parts
                for sec in doc.sections),
        })

    out = REPO / "templates" / "manis" / "letterhead_metrics.json"
    out.write_text(json.dumps({
        "all_hashes_match_reference": all(matched),
        "models_metrics": metrics,
        "note": ("Métricas de layout sem conteúdo de clientes. A validação "
                 "visual do template canônico é de Guilherme."),
    }, ensure_ascii=False, indent=2), "utf-8")
    print(f"métricas gravadas em {out.relative_to(REPO)}")
    return 0 if all(matched) else 1


if __name__ == "__main__":
    sys.exit(main())
