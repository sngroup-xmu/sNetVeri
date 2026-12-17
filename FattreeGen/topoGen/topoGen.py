"""将 construction.py 生成的 Fat-Tree 配置转换为模拟器输入。"""

import json
import shutil
from pathlib import Path


if __package__:
    from . import construction
else:
    import construction


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def build_topology(network_data):
    node_ids = {node["deviceIp"]: i for i, node in enumerate(network_data)}
    results = []
    for node_id, node in enumerate(network_data):
        device_ips = [node["deviceIp"]]
        edge_list = []
        peer_list = []
        for edge in node["edgeList"]:
            for peer in edge["peerList"]:
                local_peer_ip = peer["localPeers"][0]["peerIp"]
                local_peer_interface = peer["localPeers"][0].get("interfaceName")
                remote_peer_ip = peer["remotePeers"][0]["peerIp"]
                remote_peer_interface = peer["remotePeers"][0].get("interfaceName")
                peer_list.append({
                    "localIp": peer["localIp"],
                    "remoteIp": peer["remoteIp"],
                    "remoteAsNumber": peer["remoteAsNumber"],
                    "localAsNumber": peer["localAsNumber"],
                    "localPeerIp": local_peer_ip,
                    "remotePeerIp": remote_peer_ip,
                    "localInterfaceName": local_peer_interface,
                    "remoteInterfaceName": remote_peer_interface,
                })
            edge_list.append({
                "localIp": device_ips,
                "remoteIp": [edge["remoteIp"]],
                "localExportPolicyId": edge["localExportPolicyId"],
                "localImportPolicyId": edge["localImportPolicyId"],
                "remoteExportPolicyId": edge["remoteExportPolicyId"],
                "remoteImportPolicyId": edge["remoteImportPolicyId"],
                "remoteNodeId": node_ids[edge["remoteIp"]],
            })
        vrfmap = node["vrfMap"][0]
        physical_node = {
            "deviceIp": node["deviceIp"],
            "asNum": node["asNum"],
            "routerId": node["routerId"][0],
            "interfaceList": node["interfaceList"],
            "peerList": peer_list,
            "vrfName": vrfmap["vrfName"],
            "maxLbNum": vrfmap["maxLbNum"],
            "lbAsPathRelax": vrfmap["lbAsPathRelax"],
            "preferenceExternal": vrfmap["preferenceExternal"],
            "preferenceInternal": vrfmap["preferenceInternal"],
            "preferenceLocal": vrfmap["preferenceLocal"],
            "NetworkRouteDto": vrfmap["networkRouteList"]["NetworkRouteDto"],
            "ImportRouteDto": vrfmap["importRouteList"]["ImportRouteDto"],
            "AggregateRouteDto": vrfmap["aggregateRouteList"]["AggregateRouteDto"],
        }

        results.append({
            "NodeId": node_id,
            "deviceName": node["deviceName"],
            "deviceIp": device_ips,
            "deviceRole": node["deviceRole"],
            "region": node["region"],
            "logiArea": node["logiArea"],
            "deviceGroup": node["deviceGroup"],
            "asNum": node["asNum"],
            "physicalNodeList": [physical_node],
            "edgeList": edge_list
        })
    return results


def convert_network(network_file, output_dir, policy_file):
    with network_file.open(encoding="utf-8") as infile:
        topology = build_topology(json.load(infile))

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "topo.json").open("w", encoding="utf-8") as outfile:
        json.dump(topology, outfile, indent=4, ensure_ascii=False)
    shutil.copyfile(policy_file, output_dir / "policy.json")
    (output_dir / "topo_info.txt").write_text(
        f"Node Count: {len(topology)}\n"
        f"Source File: {network_file.name}\n"
        "Compression: disabled\n",
        encoding="utf-8",
    )


def main():
    policy_file = construction.OUTPUT_DIR / "fattree_policy.json"
    if not policy_file.is_file():
        raise SystemExit(f"缺少策略文件 {policy_file}")

    networks = construction.generate_from_cli("生成 Fat-Tree 网络配置并转换为模拟器输入")
    for path in networks:
        output_dir = DATA_DIR / path.name.removesuffix("_network.json")
        convert_network(path, output_dir, policy_file)
        print(f"{path.name} -> {output_dir}")


if __name__ == "__main__":
    main()
