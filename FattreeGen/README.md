# FattreeGen

[English](README-EN.md)

FattreeGen 用于生成不同规模的 Fat-Tree 数据中心网络，支持单源和多源最短路径计算。

- [topoGen](topoGen/topoGen.py) 构建由接入层（TOR）、汇聚层（Aggregation）和核心层（Core）组成的三层拓扑，并配置 BGP 邻居和路由宣告。
- [模拟器](simulator/) 根据拓扑和策略计算 BGP 路由，为每台设备生成一份转发表（FIB）。默认配置下，每个前缀最多保留 64 条等价多路径（ECMP）路由。

## Requirements

- **拓扑生成**需要 Python 3.9 或更高版本，仅使用标准库。
- **模拟器构建与运行**需要 JDK 8 和 Maven 3。

## How to build

从仓库根目录进入 `FattreeGen`，使用 Maven 打包模拟器。首次使用或修改 Java 源码后需要执行此步骤。

```bash
cd FattreeGen
mvn -f simulator/pom.xml package
```

## Running the FatTree 4 example

以下命令均在 `FattreeGen` 目录下执行。先运行 `topoGen` 生成默认的 FatTree 4 拓扑。这里的 4 表示每台交换机有 4 个端口（k = 4）。默认采用多源模式，8 台 TOR 各自通过 BGP 宣告自己的 Loopback0 地址（/32）。

```bash
python3 topoGen/topoGen.py
```

生成器将拓扑配置 `topo.json` 和路由策略 `policy.json` 写入 `data/fattree-4-M_multi/`。用 `-c` 将这个目录传给模拟器，即可生成所有节点的 FIB。

```bash
java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c data/fattree-4-M_multi
```

### topoGen 参数

上例省略了所有参数，等同于运行 `python3 topoGen/topoGen.py --start 4 --dest multiple`。可以通过以下参数调整拓扑规模和路由源。

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--start` | `4` | 起始 k 值，必须为正偶数。 |
| `--end` | 与 `--start` 相同 | k 的上界，不能小于起始值。省略时只生成一个拓扑。 |
| `--step` | `10` | k 的递增步长，必须为正偶数。只有当步长恰好到达上界时，才会生成该上界对应的拓扑。 |
| `--dest` | `multiple` | 指定哪些 TOR 宣告 BGP 前缀，可选 `single`（单源）或 `multiple`（多源）。 |

这里的“源”指发起路由宣告的 TOR。以 FatTree 4 为例，`--dest` 决定了模拟器需要为哪些前缀计算最短路径。

| 模式 | 路由宣告与最短路径计算 | 输出目录 |
| --- | --- | --- |
| 单源（`single`） | 仅 T1 宣告前缀，各节点计算到该前缀的最短路径。 | `data/fattree-4-M/` |
| 多源（`multiple`） | 8 台 TOR 各自宣告一个前缀，各节点分别计算到这 8 个前缀的最短路径。 | `data/fattree-4-M_multi/` |

生成器固定使用 M 模式，因此两种目录名都保留 `-M`。运行 `python3 topoGen/topoGen.py --help` 可查看参数帮助。

### BGP 路由策略（Policy）

**当前的单源和多源最短路径示例均未启用任何 BGP 路由策略。** 在生成的 `topo.json` 中，所有邻居的入站和出站策略 ID 均为 `0`，对应 `policy.json` 中的空策略 `null`。

模拟器支持按 IP 前缀、AS_PATH 或 Community 匹配路由，并通过策略设置本地优先级（Local Preference）、MED 和 Preferred Value，或修改 AS_PATH 和 Community。例如，可以为带有特定 Community 的路由提高本地优先级，影响 BGP 选路。

`topoGen` 会将 [fattree_policy.json](topoGen/output/fattree_policy.json) 复制到每个拓扑目录，命名为 `policy.json`。其中包含三个未绑定的示例策略，供自定义配置时参考。

| 策略（ID） | 匹配条件 | 执行动作 |
| --- | --- | --- |
| `prefer`（1） | Community 包含 `100:100` | 将本地优先级设为 150。 |
| `addAS`（2） | AS_PATH 为空 | 设置 Community `100:100`，并在 AS_PATH 中添加两次 AS 100。 |
| `AddMoreAs`（3） | AS_PATH 以 AS 100 结尾 | 在 AS_PATH 中再添加两次 AS 100。 |

### 模拟器输出

运行上面的 FatTree 4 多源示例后，模拟器会在终端打印以下统计信息。实际耗时随运行环境变化。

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
| `IO time` | 读取并解析配置、写入和整理结果文件的总耗时（毫秒）。 |
| `Nodes` | 节点总数及各层节点数。本例有 8 台接入交换机、8 台汇聚交换机和 4 台核心交换机。 |
| `Links` | 物理链路总数，每条双向链路只计一次。 |
| `FIB Routes` | 所有节点的直连路由和 BGP 转发路径总数。ECMP 的每个下一跳单独计数，一条包含两个下一跳的记录计为两条路由。 |

模拟器将结果写回 `-c` 指定的目录。查看节点 0 的 FIB 时，打开 `data/fattree-4-M_multi/routes/Node0` 即可。

```text
data/fattree-4-M_multi/
├── topo.json       拓扑配置
├── policy.json     路由策略
├── topo_info.txt   拓扑摘要
├── routes/         每个节点一份 FIB（Node0 至 Node19）
└── results/        节点映射、链路信息和报文空间
```

## 批量生成

将 k 的范围设为 4 到 8、步长设为 2，并切换到单源模式。以下命令一次生成三组拓扑，再依次计算各组的 FIB。

```bash
python3 topoGen/topoGen.py --start 4 --end 8 --step 2 --dest single
for k in 4 6 8; do
    java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c "data/fattree-${k}-M"
done
```

三组结果分别写入 `data/fattree-4-M/`、`data/fattree-6-M/` 和 `data/fattree-8-M/`。每个目录都有独立的 `routes/` 和 `results/`。若改用多源模式，请同时将生成命令改为 `--dest multiple`，并将循环中的路径改为 `data/fattree-${k}-M_multi`。

**重复仿真前**，请先移走同一目标目录中已有的 `routes/` 和 `results/`，避免模拟器向旧文件追加数据。
