#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Validate all ten Beryllium NVT/FTS DTBs before appended-image packaging."""
from __future__ import annotations
import argparse
import subprocess
from pathlib import Path

BOARDS = {
    "p0-v2":  (60, 0x20000),
    "p0-v2.1":  (60, 0x20001),
    "p1-v2.1":  (61, 0x20001),
    "p2-v2.1":  (62, 0x20001),
    "mp-v2.1":  (69, 0x20001),
}
FILES = {
    "nvt": {
        "p0-v2": "sdm845-xiaomi-beryllium-p0-v2-tianma.dtb",
        "p0-v2.1": "sdm845-xiaomi-beryllium-p0-v2.1-tianma.dtb",
        "p1-v2.1": "sdm845-xiaomi-beryllium-p1-v2.1-tianma.dtb",
        "p2-v2.1": "sdm845-xiaomi-beryllium-p2-v2.1-tianma.dtb",
        "mp-v2.1": "sdm845-xiaomi-beryllium-mp-v2.1-tianma.dtb",
    },
    "fts": {
        "p0-v2": "sdm845-xiaomi-beryllium-p0-v2-ebbg.dtb",
        "p0-v2.1": "sdm845-xiaomi-beryllium-p0-v2-1-ebbg.dtb",
        "p1-v2.1": "sdm845-xiaomi-beryllium-p1-v2-1-ebbg.dtb",
        "p2-v2.1": "sdm845-xiaomi-beryllium-p2-v2-1-ebbg.dtb",
        "mp-v2.1": "sdm845-xiaomi-beryllium-mp-v2-1-ebbg.dtb",
    },
}

def prop(path: Path, node: str, key: str, kind: str = "u") -> list[str]:
    # Missing optional properties are normal while walking a DT; capture stderr
    # so fdtget does not flood Actions with thousands of FDT_ERR_NOTFOUND lines.
    result = subprocess.run(
        ["fdtget", "-t", kind, str(path), node, key],
        text=True, capture_output=True, check=False,
    )
    if result.returncode:
        raise subprocess.CalledProcessError(
            result.returncode, result.args, output=result.stdout, stderr=result.stderr
        )
    return result.stdout.split()

def children(path: Path, node: str) -> list[str]:
    result = subprocess.run(
        ["fdtget", "-l", str(path), node],
        text=True, capture_output=True, check=False,
    )
    return result.stdout.splitlines() if result.returncode == 0 else []

def node_properties(path: Path, node: str) -> set[str]:
    result = subprocess.run(
        ["fdtget", "-p", str(path), node],
        text=True, capture_output=True, check=False,
    )
    if result.returncode:
        raise SystemExit(
            f"{path.name}: cannot enumerate properties at {node}: "
            f"{result.stderr.strip()}"
        )
    return set(result.stdout.split())


def walk(path: Path, node: str = "/") -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for child in children(path, node):
        child_path = (node.rstrip("/") + "/" + child) or "/"
        props = node_properties(path, child_path)
        compat = set(prop(path, child_path, "compatible", "s")) if "compatible" in props else set()
        result[child_path] = compat
        result.update(walk(path, child_path))
    return result

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dtb_dir", type=Path)
    ap.add_argument("--panel", choices=("nvt", "fts", "both"), default="both")
    args = ap.parse_args()
    selected = {k: v for k, v in FILES.items() if args.panel in ("both", k)}
    for panel, variants in selected.items():
        for variant, filename in variants.items():
            path = args.dtb_dir / filename
            if not path.is_file():
                raise SystemExit(f"MISSING: {path}")
            root = prop(path, "/", "compatible", "s")
            if "xiaomi,beryllium" not in root:
                raise SystemExit(f"{filename}: not Beryllium: {root}")
            board, msm_rev = BOARDS[variant]
            ids = prop(path, "/", "qcom,board-id")
            msm = prop(path, "/", "qcom,msm-id")
            if int(ids[0]) != board:
                raise SystemExit(f"{filename}: board ID mismatch: expected {board}, got {ids}")
            if (int(msm[0]), int(msm[1])) != (321, msm_rev):
                raise SystemExit(f"{filename}: MSM ID mismatch: expected <321 {msm_rev}>, got {msm}")
            nodes = walk(path)
            gcc = "qcom,gcc-sdm845-v2" if variant == "p0-v2" else "qcom,gcc-sdm845-v2.1"
            gcc_nodes = [n for n,c in nodes.items() if gcc in c and "qcom,gcc-sdm845" in c]
            if len(gcc_nodes) != 1:
                raise SystemExit(f"{filename}: expected one {gcc} node")
            smmu = "/soc@0/iommu@15000000"
            has_no_asid = "qcom,no-asid-retention" in subprocess.check_output(["fdtget","-p",str(path),smmu],text=True).split()
            if has_no_asid != (variant == "p0-v2"):
                raise SystemExit(f"{filename}: P0 v2-only SMMU property mismatch")
            gpu_nodes = [n for n,c in nodes.items() if {"qcom,adreno-630.2","qcom,adreno"}.issubset(c)]
            if len(gpu_nodes) != 1:
                raise SystemExit(f"{filename}: expected exactly one Adreno 630.2 node")
            gpu = gpu_nodes[0]
            if prop(path,gpu,"status","s") != ["okay"]:
                raise SystemExit(f"{filename}: GPU disabled")
            if prop(path,gpu,"reg-names","s") != ["kgsl_3d0_reg_memory","cx_mem"]:
                raise SystemExit(f"{filename}: GPU reg-names mismatch")
            for key in ("iommus","operating-points-v2","qcom,gmu"):
                prop(path,gpu,key)
            if prop(path,gpu,"interconnect-names","s") != ["gpu_icc_path"]:
                raise SystemExit(f"{filename}: KGSL requires gpu_icc_path interconnect")
            if int(prop(path,gpu,"qcom,initial-pwrlevel")[0]) != 5:
                raise SystemExit(f"{filename}: KGSL initial power level mismatch")
            expected_bus = [0,390625,585937,781250,1171875,1609375,2136718,2660156,3000000,3972656,5062500,6074218,7046875]
            actual_bus = [int(value) for value in prop(path,gpu,"qcom,bus-table-ddr")]
            if actual_bus != expected_bus:
                raise SystemExit(f"{filename}: KGSL DDR bus table mismatch: {actual_bus}")
            pwr_node = gpu + "/qcom,gpu-pwrlevels"
            if prop(path,pwr_node,"compatible","s") != ["qcom,gpu-pwrlevels"]:
                raise SystemExit(f"{filename}: KGSL legacy power-level node is missing")
            expected_levels = {
                0: (710000000, 416, 12, 11, 12),
                1: (675000000, 384, 12, 10, 12),
                2: (596000000, 320, 10, 9, 11),
                3: (520000000, 256, 9, 8, 10),
                4: (414000000, 192, 8, 7, 9),
                5: (342000000, 128, 5, 5, 7),
                6: (257000000, 64, 4, 3, 5),
                7: (0, 0, 0, 0, 0),
            }
            pwr_children = children(path,pwr_node)
            if len(pwr_children) != len(expected_levels):
                raise SystemExit(f"{filename}: expected eight KGSL power levels, found {len(pwr_children)}")
            for child in pwr_children:
                child_path = pwr_node + "/" + child
                index = int(prop(path,child_path,"reg")[0])
                actual = tuple(int(prop(path,child_path,key)[0]) for key in
                               ("qcom,gpu-freq","qcom,level","qcom,bus-freq","qcom,bus-min","qcom,bus-max"))
                if expected_levels.get(index) != actual:
                    raise SystemExit(f"{filename}: KGSL power level {index} mismatch: {actual}")


            gmu_nodes = [n for n,c in nodes.items() if "qcom,adreno-gmu-630.2" in c]
            if len(gmu_nodes) != 1:
                raise SystemExit(f"{filename}: expected one Adreno GMU")
            for key in ("reg","interrupts","clocks","power-domains"):
                prop(path,gmu_nodes[0],key)
            zap = [n for n in nodes if n.startswith(gpu+"/") and n.endswith("/zap-shader")]
            if len(zap) != 1:
                raise SystemExit(f"{filename}: missing KGSL ZAP shader")
            prop(path,zap[0],"memory-region")
            if panel == "nvt":
                panel_nodes = [n for n,c in nodes.items() if "tianma,fhd-video" in c]
                touch_nodes = [n for n,c in nodes.items() if "novatek,NVT-ts" in c]
                if len(panel_nodes) != 1 or len(touch_nodes) != 1:
                    raise SystemExit(f"{filename}: NVT requires exactly one Tianma panel and Novatek touch")
                p,t = panel_nodes[0],touch_nodes[0]
                for key in ("vddio-supply","vddpos-supply","vddneg-supply","backlight","reset-gpios"):
                    prop(path,p,key)
                if prop(path,p,"status","s") != ["okay"] or prop(path,p,"reset-gpios")[-2:] != ["6","1"]:
                    raise SystemExit(f"{filename}: Tianma panel status/reset mismatch")
                for key in ("vddio-supply","lab-supply","ibb-supply","novatek,vddio-reg-name","novatek,lab-reg-name","novatek,ibb-reg-name","novatek,reset-gpio","novatek,irq-gpio","reset-gpios","irq-gpios","pinctrl-names","pinctrl-0","pinctrl-1","novatek,config-array-size","reg"):
                    prop(path,t,key,"s" if key in ("novatek,vddio-reg-name","novatek,lab-reg-name","novatek,ibb-reg-name","pinctrl-names") else "u")
                if int(prop(path,t,"reg","x")[0],16) != 0x62:
                    raise SystemExit(f"{filename}: Novatek hardware address must be 0x62")
                if (prop(path,t,"novatek,reset-gpio")[-2:] != ["32","0"] or
                    prop(path,t,"novatek,irq-gpio")[-2:] != ["31","8193"] or
                    prop(path,t,"reset-gpios")[-2:] != ["32","0"] or
                    prop(path,t,"irq-gpios")[-2:] != ["31","1"]):
                    raise SystemExit(f"{filename}: Novatek GPIO mismatch")
                if prop(path,t,"pinctrl-names","s") != ["pmx_ts_active","pmx_ts_suspend"] or prop(path,t,"novatek,config-array-size")[0] != "2":
                    raise SystemExit(f"{filename}: Novatek pinctrl/firmware config mismatch")
                for child, fw in (("novatek,cfg_0","novatek_nt36672_e10_hw01.fw"),("novatek,cfg_1","novatek_nt36672_e10_hw02.fw")):
                    if prop(path,t+"/"+child,"novatek,fw-name","s") != [fw]:
                        raise SystemExit(f"{filename}: missing {fw}")
            else:
                panel_nodes = [n for n,c in nodes.items() if "ebbg,ft8719" in c]
                touch_nodes = [n for n,c in nodes.items() if "focaltech,focal" in c]
                if len(panel_nodes) != 1 or len(touch_nodes) != 1:
                    raise SystemExit(f"{filename}: FTS requires exactly one EBBG panel and SynThink 5.4 FocalTech touch node")
                p,t = panel_nodes[0],touch_nodes[0]
                for key in ("vddio-supply","vddpos-supply","vddneg-supply","reset-gpios","backlight"):
                    prop(path,p,key)
                if prop(path,p,"status","s") != ["okay"]:
                    raise SystemExit(f"{filename}: EBBG panel disabled")
                if int(prop(path,t,"reg","x")[0],16) != 0x38:
                    raise SystemExit(f"{filename}: FocalTech I2C address must be 0x38")
                for key in ("interrupt-parent","interrupts","focaltech,reset-gpio",
                            "focaltech,irq-gpio","vddio-supply","lab-supply","ibb-supply",
                            "pinctrl-0","pinctrl-1","pinctrl-names","focaltech,max-touch-number",
                            "focaltech,display-coords","focaltech,project-name",
                            "focaltech,lockdown-info-addr","focaltech,timeout-read-reg"):
                    prop(path,t,key,"s" if key in ("pinctrl-names","focaltech,project-name") else "u")
                if prop(path,t,"focaltech,reset-gpio")[-2:] != ["32","1"] or prop(path,t,"focaltech,irq-gpio")[-2:] != ["31","2"]:
                    raise SystemExit(f"{filename}: FocalTech reset/IRQ GPIO mismatch")
                if prop(path,t,"interrupts") != ["31","0"]:
                    raise SystemExit(f"{filename}: FocalTech IRQ interrupt specifier mismatch")
                if prop(path,t,"pinctrl-names","s") != ["pmx_ts_active","pmx_ts_suspend"]:
                    raise SystemExit(f"{filename}: SynThink 5.4 FocalTech pinctrl state mismatch")
                if "focaltech,cutoff-power" not in node_properties(path,t):
                    raise SystemExit(f"{filename}: FocalTech cutoff-power policy missing")
            print(f"PASS {panel.upper()} {variant}: board={board}, msm_id=321/{msm_rev:#x}, display/touch/GPU bindings valid")
    count = sum(len(v) for v in selected.values())
    print(f"PASS: exactly {count} board DTBs validated for {args.panel.upper()}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
