# CI toolchain policy

- Linux source baseline: upstream v6.18.70.
- CI runner: pinned Ubuntu 24.04 for a stable, known userspace ABI.
- CI compiler: official kernel.org slim LLVM/Clang **23.1.8** x86_64 toolchain.
- The toolchain is PGO-optimized specifically for Linux kernel builds and includes the AArch64 backend.
- Before installation, CI inventories and purges distro-provided Clang/LLVM packages, removes leftover compiler binaries from standard system paths, and fails if any legacy compiler or package remains.
- The installed compiler, C++ driver, linker, and archiver are verified to resolve from /opt/llvm-23.1.8/bin.
- Kernel commands use ARCH=arm64 and LLVM=/opt/llvm-23.1.8/bin/.
- ccache is enabled with a persistent GitHub Actions cache to accelerate repeated builds. Parallelism uses the runner's available CPU count.

The workflow validates toolchain installation, AArch64 backend availability, ARM64 defconfig, and kernel prepare. It does **not** claim to produce a POCO F1 bootable image: the beryllium device configuration, DTS integration, and boot-image packaging still need to be completed and tested first.

Official references:
- https://www.kernel.org/doc/html/latest/kbuild/llvm.html
- https://kernel.org/pub/tools/llvm/