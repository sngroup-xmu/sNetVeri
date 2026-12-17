# FattreeGen

[中文版](README.md)

FattreeGen generates Fat-Tree data center networks of different sizes and simulates
BGP to compute a forwarding information base (FIB) for each device. It supports
both single-source and multi-source shortest-path calculations.

- **Topology generation.** [topoGen](topoGen/topoGen.py) uses the switch port count
  *k* to build a three-tier network of top-of-rack (ToR), aggregation, and core
  switches. It also configures BGP peers and routing policies. By default, each
  ToR advertises its own Loopback0 address as a /32 prefix.
- **FIB generation.** The [simulator](simulator/) reads the topology and routing
  policies, computes BGP routes, and writes one FIB per device. For equal-cost
  multipath (ECMP) routes, it stores all selected next hops in one record and
  counts each next hop separately in the reported FIB total.

## Requirements

- **Topology generation** requires Python 3.9 or later and uses only the standard library.
- **Simulator** requires JDK 8 and Maven 3 to build. Running the packaged JAR requires Java 8.

## How to build

From the repository root, enter `FattreeGen` and build the simulator with Maven.
Run the packaging command once and repeat it whenever you change the Java source.

```bash
cd FattreeGen
mvn -f simulator/pom.xml package
```

Run the remaining commands from `FattreeGen`. Generate the default multi-source
topology with *k* = 4, then pass the directory containing `topo.json` and
`policy.json` to the simulator with `-c`.

```bash
python3 topoGen/topoGen.py
java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c data/fattree-4-M_multi
```

The simulator writes each node's FIB to
`data/fattree-4-M_multi/routes/Node<id>`. The adjacent `results/` directory
contains the node-to-device mappings and link information.

**Before rerunning a simulation**, move any existing `routes/` and `results/`
directories out of the target directory. The simulator appends to existing files.

## Simulator output

The following output comes from a run of the default multi-source example
with *k* = 4. Timings vary across runs and systems.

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
| `IO time` | Time in milliseconds spent reading and parsing the topology and policies, writing output files, and processing those files. |
| `Nodes` | Total node count, followed by the counts for the ToR, aggregation, and core layers. |
| `Links` | Number of physical links. Each bidirectional link counts once. |
| `FIB Routes` | Total number of directly connected routes and BGP forwarding paths across all nodes. Each ECMP next hop counts separately, so a record with two next hops contributes two to the total. |

## topoGen parameters

`topoGen` always uses mode M and keeps `-M` in output directory names.
Run `python3 topoGen/topoGen.py --help` to list the available options.

| Option | Default | Description |
| --- | --- | --- |
| `--start` | `4` | Initial value of *k*, the number of ports per switch. Must be a positive even integer. |
| `--end` | Same as `--start` | Upper bound for *k*. Must be at least `--start`. Omit this option to generate one topology. |
| `--step` | `10` | Increment for *k*. Must be a positive even integer. The range includes `--end` only if the increments reach it exactly. |
| `--dest` | `multiple` | Selects which ToRs originate BGP prefixes. Accepts `single` or `multiple`. |

A source is a ToR that originates a BGP prefix. The simulator computes shortest
paths separately for each prefix. Packets follow the next hops in the FIB toward
the ToR that advertised the destination prefix.

- **Single-source shortest paths** (`--dest single`). Only T1 advertises its
  Loopback0 prefix. The output directory is `data/fattree-<k>-M/`.
- **Multi-source shortest paths** (`--dest multiple`). Each ToR advertises its
  own Loopback0 prefix. Each node computes paths to every advertised prefix.
  The output directory is `data/fattree-<k>-M_multi/`.

The following example generates single-source topologies for *k* = 4, 6, and 8
and computes the FIBs for each topology in turn.

```bash
python3 topoGen/topoGen.py --start 4 --end 8 --step 2 --dest single
for k in 4 6 8; do
    java -jar simulator/target/sNetVeri-1.0-SNAPSHOT.jar -c "data/fattree-${k}-M"
done
```
