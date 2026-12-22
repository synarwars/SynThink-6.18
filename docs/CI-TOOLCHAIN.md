# CI toolchain policy

- Linux source baseline: upstream v6.18.70.
- CI compiler: official kernel.org slim LLVM/Clang **23.1.8** x86_64 toolchain.
- The toolchain is PGO-optimized for kernel builds and includes the AArch64 backend.
- CI removes distro-installed Clang/LLVM packages before installing the pinned toolchain.
- Every compiler invocation is checked against the absolute path under `/opt/llvm-23.1.8/bin`; an unrelated preinstalled Clang cannot silently take precedence.
- Build commands use `LLVM=/opt/llvm-23.1.8/bin/` and `ARCH=arm64`.
- CI caches ccache between runs to accelerate repeated compilations.

The workflow currently validates toolchain installation, ARM64 `defconfig`, and kernel `prepare`. It does **not** claim to produce a POCO F1 bootable image: the beryllium device configuration, DTS integration, and boot-image packaging still need to be completed and tested first.

Official references:
- https://www.kernel.org/doc/html/latest/kbuild/llvm.html
- https://kernel.org/pub/tools/llvm/
