# 源码身份、许可与独立环境

以指定提交 `34e3cb7bd9620ecc5d0165bf6982c2e02f77623d` 为准。该树的 Project.toml 写有 0.8.0，但上游 v0.8.0 标签实际指向 `62a250357941f938fd5bef14cc8e605b498678c8`。指定提交包含 subfloor 能量项。完整第三方工作树位于项目内的 `third_party/AURORA.jl-v0.8.0`，保持 detached HEAD、原许可证和原文件内容。项目 Git 只收 SHA 与审查文档。

Project.toml 声明 Julia 1.10 兼容下限，另要求 StyledStrings 1 和 ProgressMeter 1.11，稳妥的预检目标是 Julia 1.11 系列或按上游测试矩阵选定的版本。只有依赖解析、预编译和教程才能确认实际兼容性。本机 PATH 未发现 Julia。项目隔离方案应锁定 Julia 二进制与校验和、JULIA_PROJECT、JULIA_DEPOT_PATH、JULIA_LOAD_PATH、项目内 TMPDIR 和各库缓存。关闭用户启动文件，不改 HOME。KLU/SuiteSparse 负责稀疏求解，MAT/JLD2/NCDatasets 负责 I/O。PythonCall/CondaPkg 仅在项目私有前缀解析。CondaPkg.toml 声明 Python 3.11、cmake、ninja、gfortran、pymsis 及 iri2020，后者的 main ZIP 引用为可变入口，实际运行须先锁定版本；IRI 需要 Fortran 构建。可先审查使用已有静态剖面的路径。测试还可能获取制品和绘图依赖。本轮物理与输入门失败，未安装或初始化 Julia 环境。

工作区可用约 1.1 TiB，cgroup v1 CPU 配额 14 核等效、内存上限 288 GiB，进程可见 112 核。资源并非本轮停止原因。

GPL v3 适用于原项目副本。私下运行与向他人分发程序属于不同情形。若分发受 GPL 覆盖的程序或其派生二进制，应保留通知与许可，并按对应条款提供可获得的完整对应源码。对通过进程边界传递数据的独立程序，须依据具体组合方式审查。当前保留独立第三方树，未合并生产模型。 [GNU GPL v3](https://www.gnu.org/licenses/gpl-3.0.html) · [固定提交](https://github.com/egavazzi/AURORA.jl/tree/34e3cb7bd9620ecc5d0165bf6982c2e02f77623d)
