# FattreeGen

[中文版](README.md)

FattreeGen generates Fat-Tree data center networks of different sizes and supports
both single-source and multi-source shortest-path calculations.

- [topoGen](topoGen/topoGen.py) builds a three-tier topology of top-of-rack (ToR),
  aggregation, and core switches. It configures BGP peers and prefix advertisements.
- The [simulator](simulator/) computes BGP routes from the topology and routing
  policies and generates a forwarding information base (FIB) for each device.
  By default, it keeps up to 64 equal-cost paths per prefix for equal-cost
  multipath (ECMP) forwarding.

## Requirements

- **Topology generation** requires Python 3.9 or later and uses only the standard library.
- **Building and running the simulator** requires JDK 8 and Maven 3.

## How to build

From the repository root, enter `FattreeGen` and package the simulator with Maven.
Run the packaging command before the first simulation and whenever you change
the Java source code.

```bash
cd FattreeGen
mvn -f simulator/pom.xml package
```

## Running the FatTree 4 example

Run all remaining commands from `FattreeGen`. First, use `topoGen` to generate
the default FatTree 4 topology. The 4 refers to the number of ports per switch
(*k* = 4). In the default multi-source mode, each of the eight ToRs advertises
its own Loopback0 address as a /32 prefix through BGP.

```bash
python3 topoGen/topoGen.py
```

The generator writes the topology (`topo.json`) and routing policies
(`policy.json`) to `data/fattree-4-M_multi/`. Pass this directory to the
simulator with `-c` to generate FIBs for all nodes.

```bash
java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c data/fattree-4-M_multi
```

### topoGen parameters

The example above uses the defaults, equivalent to running
`python3 topoGen/topoGen.py --start 4 --dest multiple`. Use the following
options to change the topology size and select the route sources.

| Option | Default | Description |
| --- | --- | --- |
| `--start` | `4` | Initial value of *k*. Must be a positive even integer. |
| `--end` | Same as `--start` | Upper bound for *k*. Must be at least `--start`. Omit this option to generate one topology. |
| `--step` | `10` | Increment for *k*. Must be a positive even integer. The range includes `--end` only if the increments reach it exactly. |
| `--dest` | `multiple` | Selects which ToRs advertise BGP prefixes. Accepts `single` or `multiple`. |

A source is a ToR that originates a BGP prefix. In the FatTree 4 example,
`--dest` determines which prefixes the simulator computes shortest paths to.

| Mode | Prefix advertisements and shortest paths | Output directory |
| --- | --- | --- |
| Single-source (`single`) | Only T1 advertises a prefix. Each node computes shortest paths to that prefix. | `data/fattree-4-M/` |
| Multi-source (`multiple`) | Each of the eight ToRs advertises its own prefix. Each node computes shortest paths to all eight prefixes separately. | `data/fattree-4-M_multi/` |

The generator always uses mode M, so both directory names include `-M`.
Run `python3 topoGen/topoGen.py --help` to list the available options.

### BGP routing policies

**Neither shortest-path example applies a BGP routing policy.** In the generated
`topo.json`, all BGP peers use policy ID `0` for both import and export.
This ID refers to the empty policy named `null` in `policy.json`.

The simulator can match routes by IP prefix, AS_PATH, or BGP community.
A policy can set Local Preference, MED, or Preferred Value, or modify the
AS_PATH or communities. For example, raising Local Preference for routes
with a particular community can influence which path BGP selects.

`topoGen` copies [fattree_policy.json](topoGen/output/fattree_policy.json) into
each topology directory as `policy.json`. The file includes three example
policies for custom configurations. The generated topology leaves all three
unassigned.

| Policy (ID) | Match condition | Action |
| --- | --- | --- |
| `prefer` (1) | The route carries community `100:100`. | Set Local Preference to 150. |
| `addAS` (2) | AS_PATH is empty. | Set community `100:100` and add AS 100 twice to AS_PATH. |
| `AddMoreAs` (3) | AS_PATH ends in AS 100. | Add two more occurrences of AS 100 to AS_PATH. |

### Simulator output

The simulator prints the following statistics for the multi-source FatTree 4
example. Timings vary across systems and runs.

```text
Simulation time: 28.396 ms
IO time: 111.663 ms
Nodes: 20 (TOR: 8, Aggregation: 8, Core: 4)
Links: 32
FIB Routes: 340
```

| Field | Meaning |
| --- | --- |
| `Simulation time` | Elapsed time in milliseconds excluding I/O. Includes building the network, computing BGP routes, and generating FIBs. |
| `IO time` | Time in milliseconds spent reading and parsing configuration files, writing results, and processing output files. |
| `Nodes` | Total node count and counts by layer. This example has 8 ToR, 8 aggregation, and 4 core switches. |
| `Links` | Number of physical links. Each bidirectional link counts once. |
| `FIB Routes` | Total number of directly connected routes and BGP forwarding paths across all nodes. Each ECMP next hop counts separately, so a record with two next hops counts as two routes. |

The simulator writes results to the directory specified by `-c`. To inspect
the FIB for node 0, open `data/fattree-4-M_multi/routes/Node0`.

```text
data/fattree-4-M_multi/
├── topo.json       Topology configuration
├── policy.json     Routing policies
├── topo_info.txt   Topology summary
├── routes/         One FIB per node (Node0 through Node19)
└── results/        Node mappings, link information, and packet space
```

## Batch generation

Set *k* to range from 4 to 8 in steps of 2 and switch to single-source mode.
The following commands generate three topologies in one run and then compute
the FIBs for each topology in turn.

```bash
python3 topoGen/topoGen.py --start 4 --end 8 --step 2 --dest single
for k in 4 6 8; do
    java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c "data/fattree-${k}-M"
done
```

The three runs write to `data/fattree-4-M/`, `data/fattree-6-M/`, and
`data/fattree-8-M/`, respectively. Each directory has its own `routes/` and
`results/` subdirectories. For multi-source runs, use `--dest multiple` in the
generation command and change the path in the loop to `data/fattree-${k}-M_multi`.

**Before rerunning a simulation**, move any existing `routes/` and `results/`
directories out of the target directory. The simulator appends to existing files.
