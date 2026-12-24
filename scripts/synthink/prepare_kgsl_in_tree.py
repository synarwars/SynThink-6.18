#!/usr/bin/env python3
"""Prepare the pinned Qualcomm KGSL submodule for Linux 6.18 in-tree Kbuild.

This modifies only the ephemeral CI checkout; the git submodule commit remains
pinned and unchanged. The resulting built-in driver is used by the Beryllium
production kernel build and is validated separately from device runtime tests.
"""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
KGSL = ROOT / "drivers/gpu/kgsl"
EXPECTED = "9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473"


def main():
    if not (KGSL / "Kbuild").is_file() or not (KGSL / "config/gki_k2c.conf").is_file():
        raise SystemExit("Pinned Qualcomm KGSL submodule is missing or incomplete")

    actual = subprocess.check_output(
        ["git", "-C", str(KGSL), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != EXPECTED:
        raise SystemExit(f"Unexpected KGSL revision: {actual} (expected {EXPECTED})")

    # Kbuild takes precedence over Makefile in the kernel build system.
    # The previous experiment transformed Makefile but left the upstream
    # external-module Kbuild active, so its CONFIG_QCOM_KGSL=m override won.
    kbuild_file = KGSL / "Kbuild"
    external_kbuild = KGSL / "Kbuild.external"
    if kbuild_file.exists() and not external_kbuild.exists():
        kbuild_file.rename(external_kbuild)
    if not external_kbuild.is_file():
        raise SystemExit("Could not preserve the candidate external-module Kbuild")

    kbuild = external_kbuild.read_text(encoding="utf-8")

    # The external-module Kbuild forces CONFIG_QCOM_KGSL=m when
    # ANDROID_BUILD_TOP is unset. Remove that override for this in-tree
    # built-in experiment so the Kconfig-selected y is retained.
    lines = kbuild.splitlines()
    try:
        start = lines.index("# If we're not GVM and not in an Android tree, select KGSL config")
    except ValueError:
        raise SystemExit("KGSL external-build CONFIG override block changed")

    depth = 0
    end = None
    for index in range(start + 1, len(lines)):
        token = lines[index].strip()
        if token.startswith(("ifeq", "ifneq", "ifdef", "ifndef")):
            depth += 1
        elif token == "endif":
            depth -= 1
            if depth == 0:
                end = index
                break
    if end is None:
        raise SystemExit("Unbalanced KGSL external-build CONFIG override block")

    del lines[start:end + 1]
    kbuild = "\n".join(lines) + "\n"
    if "CONFIG_QCOM_KGSL = m" in kbuild:
        raise SystemExit("External-module override still forces KGSL=m")

    old_include = "-I$(KERNEL_SRC)/drivers/devfreq"
    if old_include not in kbuild:
        raise SystemExit("KGSL Kbuild devfreq include path changed; review before adapting")
    in_tree_kbuild = kbuild.replace(old_include, "-I$(srctree)/drivers/devfreq")
    # This is a built-in integration. The workflow separately
    # asserts CONFIG_QCOM_KGSL=y after olddefconfig; use obj-y here so the
    # upstream external-module tristate plumbing cannot silently omit the
    # composite driver from built-in.a during the in-tree integration test.
    kgsl_rule = "obj-$(CONFIG_QCOM_KGSL) += msm_kgsl.o"
    if in_tree_kbuild.count(kgsl_rule) != 1:
        raise SystemExit("Expected exactly one upstream KGSL composite object rule")
    in_tree_kbuild = in_tree_kbuild.replace(kgsl_rule, "obj-y += msm_kgsl.o")
    kbuild_file.write_text(in_tree_kbuild, encoding="utf-8")

        # DRM MSM and KGSL are built into the same vmlinux for this coexistence
    # production image. Their A6xx implementations export several identical global
    # C identifiers. Prefix the KGSL-private copies to avoid linker collisions;
    # this does not alter DRM MSM or the KGSL DT binding.
    symbol_prefixes = {
        "adreno_zap_shader_load": "kgsl_",
        "a6xx_fenced_write": "kgsl_",
        "a6xx_gmu_gx_is_on": "kgsl_",
        "a6xx_gmu_sptprac_is_on": "kgsl_",
        "a6xx_gmu_wait_for_idle": "kgsl_",
        "a6xx_gmu_remove": "kgsl_",
        "a6xx_hfi_init": "kgsl_",
        "a6xx_hfi_start": "kgsl_",
        "a6xx_hfi_stop": "kgsl_",
    }
    source_files = list(KGSL.rglob("*.c")) + list(KGSL.rglob("*.h"))
    for source_path in source_files:
        source = source_path.read_text(encoding="utf-8")
        original_source = source
        for symbol, prefix in symbol_prefixes.items():
            source = source.replace(symbol, prefix + symbol)
        if source != original_source:
            source_path.write_text(source, encoding="utf-8")
    for symbol, prefix in symbol_prefixes.items():
        renamed = prefix + symbol
        if not any(renamed in p.read_text(encoding="utf-8") for p in source_files):
            raise SystemExit(f"KGSL symbol namespace conversion missing: {renamed}")
    print("KGSL A6xx duplicate global symbols namespaced against DRM MSM")

    # Linux 6.5+ added a coresight_path argument to source enable().
    # Keep the KGSL helper's internal contract unchanged; the callback does
    # not need the path, but its exported function pointer must match 6.18.
    coresight_file = KGSL / "adreno_coresight.c"
    coresight = coresight_file.read_text(encoding="utf-8")
    old_callback = """#else
static int adreno_coresight_enable(struct coresight_device *csdev,
				struct perf_event *event, enum cs_mode mode)
{
	return _adreno_coresight_enable(csdev, event, mode);
}
#endif
"""
    new_callback = """#elif (KERNEL_VERSION(6, 5, 0) > LINUX_VERSION_CODE)
static int adreno_coresight_enable(struct coresight_device *csdev,
				struct perf_event *event, enum cs_mode mode)
{
	return _adreno_coresight_enable(csdev, event, mode);
}
#else
static int adreno_coresight_enable(struct coresight_device *csdev,
				struct perf_event *event, enum cs_mode mode,
				struct coresight_path *path)
{
	(void)path;
	return _adreno_coresight_enable(csdev, event, mode);
}
#endif
"""
    if old_callback in coresight:
        coresight = coresight.replace(old_callback, new_callback, 1)
    elif new_callback not in coresight:
        raise SystemExit("Unexpected Qualcomm KGSL CoreSight enable callback; review API adaptation")
    coresight_file.write_text(coresight, encoding="utf-8")
    verified_coresight = coresight_file.read_text(encoding="utf-8")
    if new_callback not in verified_coresight:
        raise SystemExit("Linux 6.18 CoreSight callback signature adaptation did not persist")
    print("KGSL CoreSight source callback verified for Linux 6.18 (coresight_path argument)")

# Qualcomm's 6.17+ UBWC accessor returns a const pointer and may return
    # ERR_PTR(-EOPNOTSUPP); normalize both before optional-config use.
    # The driver only reads this UBWC payload; preserve const qualification
    # in the device structure instead of discarding it through void *.
    adreno_header_file = KGSL / "adreno.h"
    adreno_header = adreno_header_file.read_text(encoding="utf-8")
    mutable_field = "void *ubwc_cfg_data;"
    const_field = "const void *ubwc_cfg_data;"
    if adreno_header.count(mutable_field) == 1:
        adreno_header = adreno_header.replace(mutable_field, const_field)
    elif adreno_header.count(const_field) != 1:
        raise SystemExit("Expected exactly one UBWC payload field in adreno.h")
    if adreno_header.count("\t" + mutable_field) != 0 or adreno_header.count("\t" + const_field) != 1:
        raise SystemExit("UBWC device payload field did not retain const qualification")
    adreno_header_file.write_text(adreno_header, encoding="utf-8")

    adreno_file = KGSL / "adreno.c"
    adreno = adreno_file.read_text(encoding="utf-8")
    mutable_decl = "struct qcom_ubwc_cfg_data *cfg = qcom_ubwc_config_get_data();"
    const_decl = "const struct qcom_ubwc_cfg_data *cfg = qcom_ubwc_config_get_data();"
    mutable_line = "\t" + mutable_decl
    const_line = "\t" + const_decl
    if adreno.count(mutable_line) == 1:
        adreno = adreno.replace(mutable_line, const_line)
    elif adreno.count(const_line) != 1:
        raise SystemExit("Expected exactly one Qualcomm UBWC accessor declaration; review upstream source")

    device_decl = "struct kgsl_device *device = KGSL_DEVICE(adreno_dev);"
    guard = "\n\tif (IS_ERR(cfg))\n\t\tcfg = NULL;"
    function_start = adreno.find("static int adreno_init_ubwc(")
    if function_start < 0:
        raise SystemExit("Could not locate the 6.17+ UBWC initializer")
    function_end = adreno.find("\nstatic ", function_start + 1)
    if function_end < 0:
        function_end = len(adreno)
    ubwc_function = adreno[function_start:function_end]
    if guard.strip() not in ubwc_function:
        if ubwc_function.count(device_decl) != 1:
            raise SystemExit("Could not uniquely locate device declaration inside UBWC initializer")
        ubwc_function = ubwc_function.replace(device_decl, device_decl + guard, 1)
        adreno = adreno[:function_start] + ubwc_function + adreno[function_end:]
    adreno_file.write_text(adreno, encoding="utf-8")
    checked = adreno_file.read_text(encoding="utf-8")
    function_start = checked.find("static int adreno_init_ubwc(")
    function_end = checked.find("\nstatic ", function_start + 1)
    if function_end < 0:
        function_end = len(checked)
    checked_function = checked[function_start:function_end]
    if checked_function.count("\t" + mutable_decl) != 0 or checked_function.count("\t" + const_decl) != 1:
        raise SystemExit("UBWC const-correct accessor conversion did not persist")
    if checked_function.count("if (IS_ERR(cfg))") != 1:
        raise SystemExit("UBWC ERR_PTR guard did not persist")
    print("KGSL UBWC accessor verified: const pointer + ERR_PTR guard")

    governor = KGSL / "config/gki_k2c.conf"
    original = governor.with_suffix(".conf.synthink-original")
    if not original.exists():
        original.write_text(governor.read_text(encoding="utf-8"), encoding="utf-8")
    conf = original.read_text(encoding="utf-8")
    if conf.count("simple_ondemand") < 2:
        raise SystemExit("Expected Qualcomm GKI governor defaults not found; review manually")
    conf = conf.replace("simple_ondemand", "msm-adreno-tz")
    governor.write_text(conf, encoding="utf-8")

    generated = kbuild_file.read_text(encoding="utf-8")
    if "CONFIG_QCOM_KGSL = m" in generated:
        raise SystemExit("In-tree Kbuild still forces KGSL to module mode")
    if not generated.startswith("# SPDX-License-Identifier"):
        raise SystemExit("Generated in-tree Kbuild validation failed")

    # The upstream Makefile is an external-module wrapper (all/modules_install)
    # and does not define obj-y. In an in-tree directory Kbuild consumes
    # Makefile, so preserve that wrapper and install the transformed object
    # declarations as the active in-tree Makefile.
    makefile = KGSL / "Makefile"
    external_makefile = KGSL / "Makefile.external"
    if makefile.exists() and not external_makefile.exists():
        makefile.rename(external_makefile)
    if not external_makefile.is_file():
        raise SystemExit("Could not preserve the candidate external-module Makefile")
    makefile.write_text(generated, encoding="utf-8")
    active = makefile.read_text(encoding="utf-8")
    if "obj-y += msm_kgsl.o" not in active:
        raise SystemExit("Active in-tree Makefile lacks the forced built-in KGSL composite object rule")
    if "simple_ondemand" in governor.read_text(encoding="utf-8"):
        raise SystemExit("KGSL governor override did not take effect")

    print(f"Prepared Qualcomm KGSL {actual} for Linux 6.18 in-tree production build")
    print("External Kbuild/Makefile preserved; KGSL composite is built into built-in.a with msm-adreno-tz selected.")
    print("Device runtime acceptance (firmware, probe, HAL and boot-to-home) remains a separate test.")


if __name__ == "__main__":
    main()
