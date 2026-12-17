# FattreeGen

[English](README-EN.md)

FattreeGen 用于生成不同规模的 Fat-Tree 数据中心网络，并通过 BGP 仿真计算每台设备的转发表（FIB）。支持单源和多源最短路径计算。

- **拓扑生成。** [topoGen](topoGen/topoGen.py) 根据参数 k 构建由 TOR、Aggregation 和 Core 组成的三层网络，配置 BGP 邻居和路由策略。默认情况下，所有 TOR 都通过 BGP 宣告各自的 Loopback0 地址（/32）。
- **转发表生成。** [模拟器](simulator/) 读取拓扑和策略，计算 BGP 路由，为每台设备输出一份 FIB。对于等价多路径（ECMP）路由，模拟器在同一条记录中保留多个下一跳，统计时每个下一跳计为一条路径。

## Requirements

- **拓扑生成**需要 Python 3.9 或更高版本，仅使用标准库。
- **模拟器构建与运行**需要 JDK 8 和 Maven 3。

## How to build

从仓库根目录进入 `FattreeGen`，使用 Maven 构建模拟器。首次构建或修改 Java 源码后执行打包命令即可。

```bash
cd FattreeGen
mvn -f simulator/pom.xml package
```

在同一目录下生成默认拓扑（k=4、多源），再用 `-c` 指定包含 `topo.json` 和 `policy.json` 的目录，生成 FIB。

```bash
python3 topoGen/topoGen.py
java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c data/fattree-4-M_multi
```

每个节点的转发表保存在 `data/fattree-4-M_multi/routes/Node<编号>` 中，节点映射和链路信息保存在同级的 `results/` 目录中。

## 模拟器输出

默认示例（k=4，多源）的一次实际运行输出如下。耗时会随运行环境变化。

```text
Simulation time: 28.396 ms
IO time: 111.663 ms
Nodes: 20 (TOR: 8, Aggregation: 8, Core: 4)
Links: 32
FIB Routes: 340
```

| 字段 | 含义 |
| --- | --- |
| `Simulation time` | 扣除 IO 后的仿真耗时（毫秒），包括构建网络、计算 BGP 路由和生成 FIB。 |
| `IO time` | 读取并解析拓扑和策略文件、写入和整理结果文件的总耗时（毫秒）。 |
| `Nodes` | 节点总数，括号内依次为接入层（TOR）、汇聚层和核心层的节点数。 |
| `Links` | 物理链路总数，每条双向链路只计一次。 |
| `FIB Routes` | 所有节点的直连路由和 BGP 转发路径总数。ECMP 的每个下一跳单独计数，因此一条含两个下一跳的记录计为两条。 |

## topoGen 参数

`topoGen` 固定使用 M 模式，输出目录名保留 `-M`。运行 `python3 topoGen/topoGen.py --help` 可查看参数。

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--start` | `4` | 起始 k 值。k 表示交换机端口数，必须为正偶数。 |
| `--end` | 与 `--start` 相同 | k 的上界，不能小于起始值。省略时只生成一个拓扑。 |
| `--step` | `10` | k 的递增步长，必须为正偶数。仅当步长恰好到达上界时才生成该上界对应的拓扑。 |
| `--dest` | `multiple` | 选择宣告 BGP 前缀的 TOR。可选 `single`（单源）或 `multiple`（多源）。 |

这里的“源”指发起路由宣告的 TOR。模拟器按前缀计算最短路径，数据包沿 FIB 中的下一跳转发到宣告该前缀的 TOR。

- **单源最短路径**（`--dest single`）仅由 T1 宣告自身的 Loopback0 前缀。输出目录为 `data/fattree-<k>-M/`。
- **多源最短路径**（`--dest multiple`）由所有 TOR 分别宣告各自的 Loopback0 前缀。每个节点分别计算到各个前缀的最短路径。输出目录为 `data/fattree-<k>-M_multi/`。

以下示例批量生成 k 为 4、6、8 的单源拓扑，并依次计算 FIB。

```bash
python3 topoGen/topoGen.py --start 4 --end 8 --step 2 --dest single
for k in 4 6 8; do
    java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c "data/fattree-${k}-M"
done
```

**重复仿真前**，请先移走目标目录中已有的 `routes/` 和 `results/`，避免模拟器向旧文件追加数据。
