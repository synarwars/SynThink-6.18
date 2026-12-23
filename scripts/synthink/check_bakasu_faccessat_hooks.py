#!/usr/bin/env python3
"""Verify the BakaSU manual faccessat hooks used by SynThink-6.18.

The pinned BakaSU manual-hook checker requires faccessat. Linux 6.18 also
exposes faccessat2, so keep both syscall entry points wired to the same
handler and preserve the flags pointer for the latter.
"""
from pathlib import Path
import re
import sys


def syscall_body(source: str, syscall: str, arity: int) -> str:
    # Match the full SYSCALL_DEFINE<n>(name, ...) declaration rather than
    # the bare syscall name, which also appears in comments and helper calls.
    pattern = (
        r"\bSYSCALL_DEFINE" + str(arity) +
        r"\s*\(\s*" + re.escape(syscall) + r"\s*,"
    )
    match = re.search(pattern, source)
    if not match:
        raise ValueError(f"missing SYSCALL_DEFINE{arity}({syscall}, ...)")
    brace = source.find("{", match.end())
    if brace < 0:
        raise ValueError(f"missing body for {syscall}")
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:index]
    raise ValueError(f"unterminated body for {syscall}")


def function_body(source: str, declaration: str, label: str) -> str:
    match = re.search(declaration, source, re.S)
    if not match:
        raise ValueError(f"missing function declaration for {label}")
    brace = source.find("{", match.end())
    if brace < 0:
        raise ValueError(f"missing body for {label}")
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:index]
    raise ValueError(f"unterminated body for {label}")


def require_call(body: str, pattern: str, label: str) -> None:
    require(
        re.search(pattern, body, re.S) is not None,
        f"missing or malformed BakaSU hook in {label}",
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main() -> int:
    source = Path("fs/open.c").read_text(encoding="utf-8")
    declaration = re.search(
        r"extern\s+int\s+ksu_handle_faccessat\s*\("
        r"\s*int\s*\*\s*dfd\s*,"
        r"\s*const\s+char\s+__user\s*\*\s*\*\s*filename_user\s*,"
        r"\s*int\s*\*\s*mode\s*,"
        r"\s*int\s*\*\s*flags\s*\)\s*;",
        source,
        re.S,
    )
    require(declaration is not None, "BakaSU faccessat handler declaration/signature missing")

    faccessat = syscall_body(source, "faccessat", 3)
    require(
        re.search(r"ksu_handle_faccessat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&mode\s*,\s*NULL\s*\)", faccessat) is not None,
        "faccessat syscall does not invoke BakaSU handler with NULL flags",
    )

    faccessat2 = syscall_body(source, "faccessat2", 4)
    require(
        re.search(r"ksu_handle_faccessat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&mode\s*,\s*&flags\s*\)", faccessat2) is not None,
        "faccessat2 syscall does not invoke BakaSU handler with its flags pointer",
    )
    require(
        re.search(r"do_faccessat\s*\(\s*dfd\s*,\s*filename\s*,\s*mode\s*,\s*flags\s*\)", faccessat2) is not None,
        "faccessat2 does not pass the possibly adjusted flags to do_faccessat",
    )


    # AArch32 common syscall entries are mapped by sys32.c to the same
    # __arm64_sys_* wrappers used by native AArch64.
    for table in ("arch/arm64/tools/syscall_32.tbl", "arch/arm64/tools/syscall_64.tbl"):
        lines = Path(table).read_text(encoding="utf-8").splitlines()
        for name in ("faccessat", "faccessat2"):
            entries = [
                line.split() for line in lines
                if line.strip() and not line.lstrip().startswith("#")
                and len(line.split()) >= 4 and line.split()[2] == name
            ]
            require(
                any(entry[3] == "sys_" + name for entry in entries),
                f"{table} does not route {name} to sys_{name}",
            )

    # AArch32 exposes the legacy access syscall and sys32.c maps its
    # common entry to the shared __arm64_sys_access wrapper. Keep that
    # entry hooked as well as faccessat/faccessat2.
    compat_access = Path("arch/arm64/tools/syscall_32.tbl").read_text(encoding="utf-8").splitlines()
    access_entries = [
        line.split() for line in compat_access
        if line.strip() and not line.lstrip().startswith("#")
        and len(line.split()) >= 4 and line.split()[2] == "access"
    ]
    require(
        any(entry[3] == "sys_access" for entry in access_entries),
        "AArch32 access syscall is missing or no longer routes to sys_access",
    )
    access_body = syscall_body(source, "access", 2)
    require(
        re.search(r"^\s*int\s+dfd\s*=\s*AT_FDCWD\s*;\s*#ifdef\s+CONFIG_KSU_MANUAL_HOOK", access_body) is not None,
        "access syscall must initialize dfd outside CONFIG_KSU_MANUAL_HOOK",
    )
    require(
        re.search(r"ksu_handle_faccessat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&mode\s*,\s*NULL\s*\)", access_body) is not None,
        "access syscall does not invoke BakaSU handler with AT_FDCWD and NULL flags",
    )
    require(
        re.search(r"do_faccessat\s*\(\s*dfd\s*,\s*filename\s*,\s*mode\s*,\s*0\s*\)", access_body) is not None,
        "access syscall does not forward possibly adjusted arguments to do_faccessat",
    )

    compat_table = Path("arch/arm64/kernel/sys32.c").read_text(encoding="utf-8")
    require(
        "__arm64_##sym" in compat_table and "[nr] = __arm64_##sym" in compat_table,
        "AArch32 compat syscall table no longer maps common entries to shared arm64 syscall wrappers",
    )



    exec_source = Path("fs/exec.c").read_text(encoding="utf-8")

    # AArch32 path-based stat variants use compat wrappers or the legacy
    # stat64 entry points; all must apply the same BakaSU path rewrite.
    for name in ("newstat", "newlstat", "newfstatat"):
        body = function_body(
            Path("fs/stat.c").read_text(encoding="utf-8"),
            r"COMPAT_SYSCALL_DEFINE" + ("4" if name == "newfstatat" else "2") +
            r"\s*\(\s*" + name + r"\s*,",
            "compat " + name,
        )
        require_call(
            body,
            r"ksu_handle_stat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&(?:flags|flag)\s*\)",
            "compat " + name,
        )
    stat_source = Path("fs/stat.c").read_text(encoding="utf-8")
    for name in ("stat64", "lstat64"):
        body = syscall_body(stat_source, name, 2)
        require_call(
            body,
            r"ksu_handle_stat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&flags\s*\)",
            name,
        )
        require_call(
            body,
            r"vfs_fstatat\s*\(\s*dfd\s*,\s*filename\s*,\s*&stat\s*,\s*flags\s*\)",
            name + " adjusted-argument forwarding",
        )

    # AArch32 execve/execveat must flow through compat argument wrappers
    # into do_execveat_common(), where the pre/post Manual Hooks live.
    compat_execve = function_body(
        exec_source, r"COMPAT_SYSCALL_DEFINE3\s*\(\s*execve\s*,", "compat execve"
    )
    require_call(compat_execve, r"compat_do_execve\s*\(", "compat execve")
    compat_execveat = function_body(
        exec_source, r"COMPAT_SYSCALL_DEFINE5\s*\(\s*execveat\s*,", "compat execveat"
    )
    require_call(compat_execveat, r"compat_do_execveat\s*\(", "compat execveat")
    compat_execve_common = function_body(
        exec_source, r"static\s+int\s+compat_do_execve\s*\(", "compat_do_execve"
    )
    require_call(compat_execve_common, r"do_execveat_common\s*\(", "compat_do_execve common route")
    compat_execveat_common = function_body(
        exec_source, r"static\s+int\s+compat_do_execveat\s*\(", "compat_do_execveat"
    )
    require_call(compat_execveat_common, r"do_execveat_common\s*\(", "compat_do_execveat common route")

    # Verify the remaining Manual Hook call sites in their owning functions.
    exec_source = Path("fs/exec.c").read_text(encoding="utf-8")
    exec_body = function_body(
        exec_source, r"static\s+int\s+do_execveat_common\s*\(", "do_execveat_common"
    )
    compat_execve_body = function_body(
        exec_source, r"static\s+int\s+compat_do_execve\s*\(", "compat_do_execve"
    )
    require_call(compat_execve_body, r"do_execveat_common\s*\(\s*AT_FDCWD", "AArch32 compat execve")
    compat_execveat_body = function_body(
        exec_source, r"static\s+int\s+compat_do_execveat\s*\(", "compat_do_execveat"
    )
    require_call(compat_execveat_body, r"do_execveat_common\s*\(\s*fd", "AArch32 compat execveat")
    require_call(exec_body, r"ksu_handle_execveat\s*\(\s*&fd\s*,\s*&filename\s*,\s*&argv\s*,\s*&envp\s*,\s*&flags\s*\)", "do_execveat_common pre-exec")
    require_call(exec_body, r"ksu_handle_post_execveat\s*\(\s*&fd\s*,\s*&filename\s*,\s*&argv\s*,\s*&envp\s*,\s*&flags\s*,\s*&retval\s*\)", "do_execveat_common post-exec")

    sys_source = Path("kernel/sys.c").read_text(encoding="utf-8")
    setresuid_body = function_body(
        sys_source, r"long\s+__sys_setresuid\s*\(", "__sys_setresuid"
    )
    require_call(setresuid_body, r"ksu_handle_setresuid\s*\(\s*ruid\s*,\s*euid\s*,\s*suid\s*\)", "__sys_setresuid")

    uid16_source = Path("kernel/uid16.c").read_text(encoding="utf-8")
    setresuid16_body = syscall_body(uid16_source, "setresuid16", 3)
    require_call(setresuid16_body, r"__sys_setresuid\s*\(\s*low2highuid\(ruid\)\s*,\s*low2highuid\(euid\)\s*,\s*low2highuid\(suid\)\s*\)", "AArch32 setresuid16")
    compat_syscalls = Path("arch/arm64/tools/syscall_32.tbl").read_text(encoding="utf-8").splitlines()
    require(any(line.split()[2:4] == ["setresuid", "sys_setresuid16"] for line in compat_syscalls if line.strip() and not line.lstrip().startswith("#")), "AArch32 setresuid16 table entry missing")
    require(any(line.split()[2:4] == ["setresuid32", "sys_setresuid"] for line in compat_syscalls if line.strip() and not line.lstrip().startswith("#")), "AArch32 setresuid32 table entry missing")

    read_source = Path("fs/read_write.c").read_text(encoding="utf-8")
    read_body = syscall_body(read_source, "read", 3)
    require_call(read_body, r"ksu_handle_sys_read\s*\(\s*fd\s*,\s*&buf\s*,\s*&count\s*\)", "read")
    require_call(read_body, r"ksys_read\s*\(\s*fd\s*,\s*buf\s*,\s*count\s*\)", "read adjusted arguments")

    stat_source = Path("fs/stat.c").read_text(encoding="utf-8")

    # Keep AArch32 legacy fstat and fstat64 routed to their ABI-matching handlers.
    compat_stat_table = Path("arch/arm64/tools/syscall_32.tbl").read_text(encoding="utf-8").splitlines()
    # syscall_32.tbl columns are: nr, abi, name, native entry, compat entry.
    # fstat has a native sys_newfstat entry but must use compat_sys_newfstat
    # for AArch32; fstat64/fstatat64 use their explicitly ABI-aware entries.
    expected_stat_routes = {
        "fstat": ("108", 4, "compat_sys_newfstat"),
        "fstat64": ("197", 3, "sys_fstat64"),
        "fstatat64": ("327", 3, "sys_fstatat64"),
    }
    for syscall, (expected_nr, handler_column, expected_handler) in expected_stat_routes.items():
        rows = [
            line.split() for line in compat_stat_table
            if line.strip() and not line.lstrip().startswith("#")
            and len(line.split()) >= 4 and line.split()[2] == syscall
        ]
        require(
            any(row[0] == expected_nr and len(row) > handler_column
                and row[handler_column] == expected_handler for row in rows),
            f"AArch32 {syscall} nr {expected_nr} must route through column "
            f"{handler_column + 1} to {expected_handler}",
        )

    stat_checks = (
        ("newfstatat", 4, r"ksu_handle_stat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&flag\s*\)"),
        ("newfstat", 2, r"ksu_handle_newfstat_ret\s*\(\s*&fd\s*,\s*&statbuf\s*\)"),
        ("fstat64", 2, r"ksu_handle_fstat64_ret\s*\(\s*&fd\s*,\s*&statbuf\s*\)"),
        ("fstatat64", 4, r"ksu_handle_stat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&flag\s*\)"),
    )
    for name, arity, pattern in stat_checks:
        require_call(syscall_body(stat_source, name, arity), pattern, name)

    # AArch32 legacy newfstat writes struct compat_stat, not native
    # struct stat. Do not pass its pointer to the native BakaSU return hook.
    compat_newfstat = function_body(
        stat_source,
        r"COMPAT_SYSCALL_DEFINE2\s*\(\s*newfstat\s*,",
        "compat newfstat",
    )
    require_call(compat_newfstat, r"vfs_fstat\s*\(\s*fd\s*,\s*&stat\s*\)", "compat newfstat source stat")
    require_call(compat_newfstat, r"cp_compat_stat\s*\(\s*&stat\s*,\s*statbuf\s*\)", "compat newfstat compat layout copy")
    require(
        "ksu_handle_newfstat_ret" not in compat_newfstat
        and "ksu_handle_fstat64_ret" not in compat_newfstat,
        "compat newfstat must not pass struct compat_stat to native/stat64 return hooks",
    )

    # statx is the modern path-based metadata syscall. Apply the same
    # BakaSU path rewrite before getname_maybe_null() resolves the pathname.
    statx_body = syscall_body(stat_source, "statx", 5)
    require_call(
        statx_body,
        r"if\s*\(\s*filename\s*\)\s*ksu_handle_stat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&ksu_flags\s*\)",
        "statx",
    )
    require_call(statx_body, r"flags\s*=\s*ksu_flags\s*;", "statx adjusted flags forwarding")
    require_call(statx_body, r"int\s+ksu_flags\s*=\s*flags\s*;", "statx flags snapshot")
    require_call(
        statx_body,
        r"do_statx\s*\(\s*dfd\s*,\s*name\s*,\s*flags\s*,\s*mask\s*,\s*buffer\s*\)",
        "statx adjusted dirfd/flags forwarding",
    )
    require_call(
        statx_body,
        r"do_statx_fd\s*\(\s*dfd\s*,\s*flags\s*&\s*~AT_NO_AUTOMOUNT\s*,\s*mask\s*,\s*buffer\s*\)",
        "statx fd-only path",
    )
    hook_pos = statx_body.find("ksu_handle_stat")
    resolve_pos = statx_body.find("getname_maybe_null")
    require(
        hook_pos >= 0 and resolve_pos > hook_pos,
        "statx must rewrite the pathname before getname_maybe_null resolves it",
    )

    # The pinned BakaSU release declares STAT_COMPAT, but that enum alone
    # does not provide a compat layout. Guard against wiring a compat_stat
    # pointer into the shared helper until its st_size layout is explicit.
    bakasu_runtime = Path("KernelSU/kernel/runtime/ksud_integration.c").read_text(encoding="utf-8")
    common_stat_helper = function_body(
        bakasu_runtime,
        r"static\s+__always_inline\s+void\s+ksu_common_newfstat_ret\s*\(",
        "BakaSU ksu_common_newfstat_ret",
    )
    require(
        re.search(r"STAT_COMPAT\s*,\s*//\s*struct compat_stat", bakasu_runtime) is not None,
        "pinned BakaSU stat layout enum no longer declares STAT_COMPAT; review the upstream API",
    )
    compat_wrapper_present = re.search(
        r"ksu_common_newfstat_ret\s*\([^;]*STAT_COMPAT\s*\)", bakasu_runtime, re.S
    ) is not None
    compat_layout_present = (
        re.search(r"offsetof\s*\(\s*struct compat_stat\s*,\s*st_size\s*\)", common_stat_helper) is not None
        and re.search(r"sizeof\s*\([^)]*compat_stat[^)]*st_size", common_stat_helper) is not None
    )
    require(
        compat_wrapper_present == compat_layout_present,
        "BakaSU compat-stat wrapper and compat_stat st_size layout handling must be added together",
    )

    reboot_source = Path("kernel/reboot.c").read_text(encoding="utf-8")
    reboot_body = syscall_body(reboot_source, "reboot", 4)
    require_call(reboot_body, r"ksu_handle_sys_reboot\s*\(\s*magic1\s*,\s*magic2\s*,\s*cmd\s*,\s*&arg\s*\)", "reboot")

    print("BakaSU audit passed: Manual Hook call sites, access/faccessat/faccessat2, AArch32 execve/execveat/setresuid routing, and compat_stat layout safety (compat return hook remains intentionally unimplemented).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
