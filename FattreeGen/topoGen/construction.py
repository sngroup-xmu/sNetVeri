import argparse
import json
import ipaddress
import time
from collections import defaultdict
from pathlib import Path


OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def generate_as(nodes, k, start=65000):
    """
    为 Fat-Tree 节点分配 AS 号
    规则：
    1. Tor 和 Aggregation 每个节点拥有独立的 AS。
    2. Core 节点如果连接的 Aggregation 集合相同，则 AS 相同。
    """
    as_map = {}
    current_as = start

    num_in_pod = k // 2

    # 1. 为 Tor 和 Aggregation 分配独立 AS
    for node in nodes:
        if node.startswith('T') or node.startswith('A'):
            as_map[node] = current_as
            current_as += 1

    # 2. 为 Core 分配 AS (分组分配)
    # Fat-Tree 规则：C1..C(k/2) 连往每个 Pod 的第1个 Agg
    # 因此 C1..C(k/2) 是一组，C(k/2+1)..Ck 是一组...
    core_nodes = [n for n in nodes if n.startswith('C')]
    # 按照编号数字排序，确保 C1, C2, C3... 的顺序
    core_nodes.sort(key=lambda x: int(x[1:]))

    for i in range(len(core_nodes)):
        # 每 num_in_pod (即 k/2) 个 Core 节点换一个 AS
        if i > 0 and i % num_in_pod == 0:
            current_as += 1

        as_map[core_nodes[i]] = current_as

    # 为最后一组 Core 后的下一个节点预留 AS 增加
    return as_map
def generate_interface(device_ips,adjacency_list,start_ip="60.0.0.0"):
    peers = {}
    interfaces = defaultdict(list)
    current_base_ip = ipaddress.IPv4Address(start_ip)
    node_interface_counters = defaultdict(lambda: 2)
    # 记录已经处理过的链路，避免 A-B 和 B-A 重复分配不同的 IP
    processed_links = set()

    for node in adjacency_list:
       interfaces[node].append({
                "ip": device_ips[node],
                "interfaceId": 1,
                "interfaceName": "Loopback0"})
       for neighbor in adjacency_list[node]:
        try:
            # 使用 eval 或简易字符串处理提取node
            peer_pair = (node, neighbor)
            u, v = peer_pair
        except:
            continue

        # 创建一个无序的键来代表这条链路
        link_id = tuple(sorted([u, v]))

        if link_id not in processed_links:
            # 为这对邻居分配一个新的 /31 网段
            # .0 给一端，.1 给另一端
            ip_a = str(current_base_ip)
            ip_b = str(current_base_ip + 1)
            id_u = node_interface_counters[u]
            id_v = node_interface_counters[v]

            node_interface_counters[u] += 1
            node_interface_counters[v] += 1
            # 存储映射关系（双向都存，方便后续查询）
            peers[(u, v)] = {
                "local_ip": ip_a,
                "peer_ip": ip_b,
                "mask": "31",
                "local_interface_id": id_u,
                "local_interface_name": f"Gi0/{id_u}",
                "remote_interface_id": id_v,
                "remote_interface_name": f"Gi0/{id_v}"
            }
            peers[(v, u)] = {
                "local_ip": ip_b,
                "peer_ip": ip_a,
                "mask": "31",
                "local_interface_id": id_v,
                "local_interface_name": f"Gi0/{id_v}",
                "remote_interface_id": id_u,
                "remote_interface_name": f"Gi0/{id_u}"
            }

            interfaces[u].append({
                "ip": ip_a,
                "interfaceId": id_u,
                "interfaceName": f"Gi0/{id_u}",
            })
            interfaces[v].append({
                "ip": ip_b,
                "interfaceId": id_v,
                "interfaceName": f"Gi0/{id_v}",
            })
            processed_links.add(link_id)
            # 移动到下一个 /31 网段 (增加 256 个 IP)
            current_base_ip += 256

    return interfaces,peers
def generate_device_ips(nodes, start_ip="20.0.0.1"):
    """
    为 .in 文件中的每个节点分配递增的 IP 地址
    """
    ip_map = {}
    current_ip = ipaddress.IPv4Address(start_ip)

    for node in nodes:
        ip_map[node] = str(current_ip)
        current_ip += 2  # 自动处理进位，例如 20.0.0.255 -> 20.0.1.0
    return ip_map
def generate_all(nodes,adjacency_list,dest,device_ips,interface,peers,device_as,output_file):
    results = []


    for node in nodes:
        device_name=str(node)
        device_ip = device_ips[node]
        device_role =""
        if node.startswith('T'):
            device_role="TOR"
        elif node.startswith('A'):
            device_role="AGGREGATION"
        elif node.startswith('C'):
            device_role="CORE"
        device_group="group"
        region="region"
        logi_area="area"
        routerId= [device_ip]
        asNum=str(device_as[node])
        vrfMap=[]
        network_route_dto=[]
        if node in dest:
            loopback = next(i for i in interface[node] if i["interfaceName"] == "Loopback0")
            network_route_dto.append({
                "segment": f"{loopback['ip']}/32",
                "NetworkPolicyName": "null",
                "id": 0
            })
        network_route_list = {
            "NetworkRouteDto": network_route_dto,
        }
        import_route_list = {
            "ImportRouteDto": [],
        }
        aggregate_route_list = {
            "AggregateRouteDto": [],
        }
        vrfMap.append({
            "deviceIp":device_ip,
            "vrfName": "_public_",
            "maxLbNum": "64",
            "lbAsPathRelax": "true",
            "preferenceExternal": "120",
            "preferenceInternal": "255",
            "preferenceLocal": "200",
            "networkRouteList": network_route_list,
            "importRouteList": import_route_list,
            "aggregateRouteList": aggregate_route_list,
        }
        )
        interface_list=[]
        for interf in interface[node]:
            if interf["interfaceName"] == "Loopback0":
                interface_list.append({
                    "segment": interf["ip"]+"/32",
                    "nextHop": "null",
                    "deviceIp": device_ip,
                    "interfaceName": interf["interfaceName"],
                    "interfaceId": interf["interfaceId"],
                    "peerIp": interf["ip"],
                    "mask":"32",
                    "type": "PHYSICAL"
                })
            else:
                interface_list.append({
                    "segment": interf["ip"] + "/31",
                    "nextHop": "null",
                    "deviceIp": device_ip,
                    "interfaceName": interf["interfaceName"],
                    "interfaceId": interf["interfaceId"],
                    "peerIp": interf["ip"],
                    "mask": "31",
                    "type": "PHYSICAL"
                })
        edge_list=[]
        for neighbor in adjacency_list[node]:
            peer_list=[]
            local_peers=[]
            local_peers.append({
                "peerIp":peers[(node,neighbor)]["local_ip"],
                "interfaceName":peers[(node,neighbor)]["local_interface_name"],
            })
            remote_peers=[]
            remote_peers.append({
                "peerIp":peers[(node,neighbor)]["peer_ip"],
                "interfaceName":peers[(node,neighbor)]["remote_interface_name"],
            })
            peer_list.append({
                "localIp": device_ip,
                "localDeviceName": str(node),
                "remoteIp": device_ips[neighbor],
                "remoteDeviceName": str(neighbor),
                "localPeers":local_peers,
                "remotePeers": remote_peers,
                "remoteAsNumber": str(device_as[neighbor]),
                "localAsNumber": str(device_as[node]),
                    }
            )
            edge_list.append({
                "localIp": device_ip,
                "localDeviceName":str(node),
                "remoteIp": device_ips[neighbor],
                "remoteDeviceName":str(neighbor),
                "localExportPolicyName": "null",
                "localExportPolicyId": 0,
                "localImportPolicyName": "null",
                "localImportPolicyId": 0,
                "remoteExportPolicyName": "null",
                "remoteExportPolicyId": 0,
                "remoteImportPolicyName": "null",
                "remoteImportPolicyId": 0,
                "peerList":peer_list
            })

        results.append({
            "deviceName": device_name,
            "deviceIp": device_ip,
            "deviceRole": device_role,
            "deviceGroup": device_group,
            "region": region,
            "logiArea": logi_area,
            "routerId": routerId,
            "asNum": asNum,
            "vrfMap": vrfMap,
            "routePolicy": [],
            "interfaceList": interface_list,
            "edgeList": edge_list
        })

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

def generate_fattree(k):
    """
    生成 Fat-Tree 拓扑的邻接关系
    k: 端口数 (必须为偶数)
    """
    if k % 2 != 0:
        raise ValueError("k must be even")
    num_in_pod = k // 2
    num_pods = k
    num_core = (k // 2) ** 2

    # 1. 生成节点名称
    tor_nodes = [f"T{i+1}" for i in range(num_pods * num_in_pod)]
    agg_nodes = [f"A{i+1}" for i in range(num_pods * num_in_pod)]
    core_nodes = [f"C{i+1}" for i in range(num_core)]
    nodes = tor_nodes + agg_nodes + core_nodes
    adj = {node: [] for node in nodes}

    # 2. 连接 Pod 内部 (Tor <-> Aggregation)
    # 每个 Pod 内部是一个全连接（Bipartite）
    for pod in range(num_pods):
        pod_offset = pod * num_in_pod
        for t_idx in range(num_in_pod):
            tor_name = tor_nodes[pod_offset + t_idx]
            for a_idx in range(num_in_pod):
                agg_name = agg_nodes[pod_offset + a_idx]
                # 双向连接
                adj[tor_name].append(agg_name)
                adj[agg_name].append(tor_name)

    # 3. 连接 Core 和 Aggregation
    # 每个 Aggregation 交换机连接到 k/2 个 Core 交换机
    for pod in range(num_pods):
        for a_idx in range(num_in_pod):
            agg_name = agg_nodes[pod * num_in_pod + a_idx]
            # a_idx 决定了该 Agg 交换机连接哪一组 Core 节点
            # 规则：第 i 个 Agg 交换机连接到第 i 组 Core 节点（共 k/2 个）
            for c_idx in range(num_in_pod):
                core_name = core_nodes[a_idx * num_in_pod + c_idx]
                adj[agg_name].append(core_name)
                adj[core_name].append(agg_name)

    return nodes, adj, tor_nodes


def export_results(nodes=0,edges=0,execution_time=0.0,result_file="parse_result.txt"):
    with open(result_file, 'w') as f:
        f.write(f"Node Count: {nodes}\n")
        f.write(f"Edge Count: {edges}\n")
        f.write(f"Total Parse Time: {execution_time:.4f}S\n")


def batch_process_fattrees(output_dir, start=40, end=90, dest_type="multiple", step=10):
    """批量生成 Fat-Tree，返回本次生成的网络文件路径。"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    generated = []
    suffix = "_multi" if dest_type == "multiple" else ""
    for k in range(start, end + 1, step):
        name = f"fattree-{k}-M{suffix}"
        print(f"Generating {name} ...")
        start_time = time.time()
        nodes, adj, tor_nodes = generate_fattree(k)
        dests = tor_nodes[:1] if dest_type == "single" else tor_nodes
        device_ips = generate_device_ips(nodes)
        interfaces, peers = generate_interface(device_ips, adj)
        device_as = generate_as(nodes, k)
        network_file = output_dir / f"{name}_network.json"
        generate_all(nodes, adj, dests, device_ips, interfaces, peers,
                     device_as, network_file)
        export_results(
            nodes=len(nodes),
            edges=sum(len(neighbors) for neighbors in adj.values()),
            execution_time=time.time() - start_time,
            result_file=output_dir / f"{name}_parse.txt",
        )
        generated.append(network_file)
    return generated


def generate_from_cli(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--start", type=int, default=4, help="起始 k 值，默认 4")
    parser.add_argument("--end", type=int, help="结束 k 值，默认与 start 相同")
    parser.add_argument("--step", type=int, default=10, help="k 的步长，默认 10")
    parser.add_argument("--dest", choices=["single", "multiple"], default="multiple",
                        help="最短路径的路由源：single 仅 T1，multiple 为所有 TOR（默认）")
    args = parser.parse_args()
    end = args.start if args.end is None else args.end
    if args.step <= 0 or args.step % 2:
        parser.error("step 必须是正偶数，以保证 k 为偶数")
    if args.start < 2 or args.start % 2 or end < args.start:
        parser.error("start 必须是正偶数，end 不能小于 start")
    return batch_process_fattrees(
        OUTPUT_DIR, start=args.start, end=end, dest_type=args.dest, step=args.step
    )


if __name__ == "__main__":
    generate_from_cli("生成 Fat-Tree 网络配置")
