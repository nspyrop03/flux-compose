import argparse
import json
from pathlib import Path


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def build_topology(node_count, numas_per_node, cores_per_numa, host_prefix):
    nodes, edges, hosts = [], [], []

    def add_vertex(kind, name, local_id, rank, parent=None):
        uid = len(nodes)
        path = f"/{name}"
        if parent is not None:
            parent_path = nodes[parent]["metadata"]["paths"]["containment"]
            path = f"{parent_path}/{name}"
            edges.append({
                "source": str(parent),
                "target": str(uid),
                "metadata": {
                    "subsystem": "containment",
                    "relationship": "contains",
                },
            })

        nodes.append({
            "id": str(uid),
            "metadata": {
                "type": kind,
                "name": name,
                "id": local_id,
                "uniq_id": uid,
                "rank": rank,
                "unit": "count",
                "paths": {"containment": path},
            },
        })
        return uid

    cluster = add_vertex("cluster", "cluster0", 0, -1)
    for rank in range(node_count):
        host = f"{host_prefix}{rank + 1}"
        hosts.append(host)
        node = add_vertex("node", host, rank, rank, cluster)

        for numa_id in range(numas_per_node):
            numa = add_vertex("numanode", f"numanode{numa_id}", numa_id, rank, node)
            first_core = numa_id * cores_per_numa
            for core in range(first_core, first_core + cores_per_numa):
                add_vertex("core", f"core{core}", core, rank, numa)

    cores_per_node = numas_per_node * cores_per_numa
    ranks = "0" if node_count == 1 else f"0-{node_count - 1}"
    cores = "0" if cores_per_node == 1 else f"0-{cores_per_node - 1}"
    graph = {"graph": {"nodes": nodes, "edges": edges}}
    inventory = {
        "version": 1,
        "execution": {
            "R_lite": [{"rank": ranks, "children": {"core": cores}}],
            "nodelist": hosts,
        },
    }
    return graph, inventory


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic Fluxion NUMA topology."
    )
    parser.add_argument("--nodes", required=True, type=positive_int)
    parser.add_argument("--numas-per-node", required=True, type=positive_int)
    parser.add_argument("--cores-per-numa", required=True, type=positive_int)
    parser.add_argument("--host-prefix", default="replicas-node-")
    parser.add_argument("--r-output", type=Path, help="Write the matching Flux R inventory.")
    args = parser.parse_args()

    graph, inventory = build_topology(
        args.nodes, args.numas_per_node, args.cores_per_numa, args.host_prefix
    )
    if args.r_output:
        args.r_output.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(graph, indent=2))


if __name__ == "__main__":
    main()
