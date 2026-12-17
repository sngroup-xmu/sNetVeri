package xmu;

import xmu.builder.NodeBuilder;
import xmu.builder.PolicyBuilder;
import xmu.config.policy.PolicyConfig;
import xmu.config.topo.NodeConfig;
import xmu.input.CLIParser;
import xmu.input.FileParser;
import xmu.network.Context;
import xmu.network.routes.RouteMap;
import xmu.simulator.Dijkstra.Dijkstra;
import xmu.util.TimeStats;

import java.util.List;

public class Main {
    private static final int BATCH_SIZE = 50;

    public static void main(String[] args) {
        CLIParser cli = CLIParser.parse(args);
        TimeStats.reset();
        long start = System.nanoTime();
        List<NodeConfig> nodes = FileParser.parseTopology(cli.getConfigPath());
        List<PolicyConfig> policies = FileParser.parsePolicy(cli.getConfigPath());
        TimeStats.addIoTime(System.nanoTime() - start);

        Context context = new Context();
        NodeBuilder.build(nodes, context);
        PolicyBuilder.build(policies, context);
        RouteMap.routeMap(context);
        long fibRoutes = Dijkstra.run(BATCH_SIZE, cli.getConfigPath(), CLIParser.COM_PRINT, context);
        TimeStats.printReport(System.nanoTime() - start);

        int tor = 0, aggregation = 0, core = 0;
        long links = 0;
        for (NodeConfig node : nodes) {
            switch (node.deviceRole) {
                case "TOR": tor++; break;
                case "AGGREGATION": aggregation++; break;
                case "CORE": core++; break;
            }
            // Each physical link appears at both endpoints.
            links += node.edgeList.stream().filter(edge -> node.nodeId < edge.remoteNodeId).count();
        }
        System.out.printf("Nodes: %d (TOR: %d, Aggregation: %d, Core: %d)%n",
                nodes.size(), tor, aggregation, core);
        System.out.println("Links: " + links);
        System.out.println("FIB Routes: " + fibRoutes);
    }
}
