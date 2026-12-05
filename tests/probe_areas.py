"""TiVA 지역(REF_AREA) 구성 진단. 판이 바뀌어 경제 목록이 달라졌을 때 세계(W) 합계가 어떤 코드로 나뉘는지 확인한다.

MAINLV에서 전 산업(_T), 상대국 W 기준 VALU·EXGR를 모든 REF_AREA에 대해 받고,
EXGRVA에서 한국 총수출에 들어간 원천 지역별 부가가치를 받아 표로 출력한다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yaml  # noqa: E402
from sdmx import SdmxClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "probe_out"
OUT.mkdir(exist_ok=True)
cfg = yaml.safe_load((ROOT / "config" / "tiva.yaml").read_text())
econ = set(cfg["codes"]["economies"])
year = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 2022

c = SdmxClient("https://sdmx.oecd.org/public/rest", "OECD.STI.PIE", min_interval=7, timeout=300, max_retries=5)
flows = {f.id: f for f in c.dataflows() if "TIVA" in f.id.upper()}

fs = c.structure(flows["DSD_TIVA_MAINLV@DF_MAINLV"])
names = fs.codelists.get("REF_AREA", {})
df = c.data(fs, {"MEASURE": ["VALU", "EXGR"], "ACTIVITY": ["_T"], "COUNTERPART_AREA": ["W"]}, year, year)
df.to_csv(OUT / f"areas_mainlv_{year}.csv", index=False)
p = df.pivot_table(index="REF_AREA", columns="MEASURE", values="value", aggfunc="first")
w = p.loc["W"]
p["VALU_%W"] = p["VALU"] / w["VALU"] * 100
p["in_config"] = p.index.isin(econ)
p["name"] = [str(names.get(i, "")) for i in p.index]
print(f"\n== MAINLV {year}, _T, 상대국 W ==")
print(p.sort_values("VALU", ascending=False).to_string())
print("\n설정 경제 합계 VALU %W:", round(p.loc[p.in_config, "VALU_%W"].sum(), 3))
print("설정 외 코드:", sorted(set(p.index) - econ))

fe = c.structure(flows["DSD_TIVA_EXGRVA@DF_EXGRVA"])
de = c.data(fe, {"VALUE_ADDED_SOURCE_ACTIVITY": ["_T"], "EXPORTING_AREA": ["KOR", "DEU"],
                 "EXPORTING_ACTIVITY": ["_T"]}, year, year)
de.to_csv(OUT / f"areas_exgrva_{year}.csv", index=False)
q = de.pivot_table(index="VALUE_ADDED_SOURCE_AREA", columns="EXPORTING_AREA", values="value", aggfunc="first")
q["in_config"] = q.index.isin(econ)
print(f"\n== EXGRVA {year}, 원천 지역별 KOR·DEU 총수출 내 부가가치 ==")
print(q.sort_values("KOR", ascending=False).to_string())
