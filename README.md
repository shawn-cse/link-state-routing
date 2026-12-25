# MetroNet Dhaka — Link State Routing Simulator

A Python implementation of **Link State Routing** for the MetroNet Dhaka fiber-optic backbone. The simulator models an 8-PoP city-wide network, runs **Dijkstra's algorithm** from any chosen source PoP to compute least-latency paths, generates forwarding tables, and simulates fiber link failures with a before/after comparison.

**Repository:** https://github.com/shawn-cse/link-state-routing.git

---

## Table of Contents

- [Overview](#overview)
- [Network Topology](#network-topology)
- [Features](#features)
- [Requirements](#requirements)
- [How to Run](#how-to-run)
- [Menu Options](#menu-options)
- [Example Output](#example-output)
- [Algorithm Details](#algorithm-details)
- [Failure Simulation](#failure-simulation)
- [Project Structure](#project-structure)
- [Complexity](#complexity)
- [References](#references)

---

## Overview

MetroNet Dhaka is a fiber-optic Internet Service Provider backbone connecting eight Points of Presence (PoPs) across Dhaka. Every PoP runs a link state routing protocol: each router floods its link costs to all other routers, so every node holds the same complete topology (the Link State Database), and then runs Dijkstra's algorithm to build its own forwarding table.

The primary Data Center at **Mohakhali** hosts the company's cloud, DNS and video-streaming servers. The simulator shows that traffic from the Data Center reaches every PoP over the least-latency path, and how routing recovers when a fiber link is cut.

---

## Network Topology

### Points of Presence (8)

| # | PoP | Short Label |
|---|---|---|
| 1 | Uttara | U |
| 2 | Bashundhara | Bs |
| 3 | Banani | B |
| 4 | Gulshan | G |
| 5 | Mirpur | Mi |
| 6 | Mohakhali | M |
| 7 | Dhanmondi | D |
| 8 | Motijheel | Mt |

### Fiber Links (13)

Costs are one-way propagation latency in milliseconds.

| Link | Cost (ms) |
|---|---|
| Uttara – Bashundhara | 4 |
| Uttara – Banani | 6 |
| Uttara – Mirpur | 9 |
| Bashundhara – Gulshan | 5 |
| Bashundhara – Motijheel | 12 |
| Banani – Gulshan | 3 |
| Banani – Mohakhali | 2 |
| Mirpur – Mohakhali | 5 |
| Mirpur – Dhanmondi | 6 |
| Mohakhali – Gulshan | 4 |
| Mohakhali – Dhanmondi | 7 |
| Gulshan – Motijheel | 8 |
| Dhanmondi – Motijheel | 5 |

All links are bidirectional with equal cost in both directions. PoP pairs with no direct link have cost ∞.

---

## Features

- **Interactive numbered menu:** select any PoP by number, with no need to type names.
- **Full Dijkstra iteration table:** prints `N′`, `D(v)` and `p(v)` at every step using lecture notation.
- **Path reconstruction:** backtracks through `p(v)` to build the full least-cost path.
- **Forwarding table:** lists destination and next hop for any chosen source.
- **Failure simulation:** cuts any link and compares distances, next hops and paths before and after.
- **Input validation:** rejects invalid PoP numbers, the same PoP twice, non-existent links, and negative, non-finite or asymmetric costs.
- **Unreachable destination handling:** prints `inf`, `Unreachable` and an explicit warning.
- **No ready-made shortest-path library:** only Python's standard `heapq` is used for the priority queue.

---

## Requirements

- Python 3.8 or later
- Standard library only (`sys`, `heapq`, `math`), with no external packages

---

## How to Run

```bash
git clone https://github.com/shawn-cse/link-state-routing.git
cd link-state-routing
python metronet.py
```

The program starts with a main menu. No command-line arguments are needed.

---

## Menu Options

```
=======================================================
  METRONET DHAKA — LINK STATE ROUTING SIMULATOR
=======================================================
  1.  Run Dijkstra (normal topology)
  2.  Failure simulation (cut a link)
  3.  Manual Dijkstra table
  4.  Exit
-------------------------------------------------------
  Select option (1-4):
```

| Option | What it does |
|---|---|
| **1** | Select a source PoP, run Dijkstra, and print the iteration table, all paths, distances and the forwarding table |
| **2** | Select a source PoP, choose two PoPs to cut, re-run Dijkstra and print a before/after comparison |
| **3** | Select a source PoP and print a compact distance table |
| **4** | Exit the program |

Every PoP prompt shows the same numbered menu:

```
----------------------------------------
  Available PoPs:
----------------------------------------
    1. Uttara
    2. Bashundhara
    3. Banani
    4. Gulshan
    5. Mirpur
    6. Mohakhali
    7. Dhanmondi
    8. Motijheel
----------------------------------------
  Select source PoP (number):
```

---

## Example Output

### Normal Topology (source = Mohakhali)

**Iteration table**

```
Step | Added | N-prime                           | U       | Bs      | B       | G       | Mi      | D       | Mt
   0 | M     | M                                 | inf,-   | inf,-   | 2,M     | 4,M     | 5,M     | 7,M     | inf,-
   1 | B     | M,B                               | 8,B     | inf,-   | 2,M     | 4,M     | 5,M     | 7,M     | inf,-
   2 | G     | M,B,G                             | 8,B     | 9,G     | 2,M     | 4,M     | 5,M     | 7,M     | 12,G
   3 | Mi    | M,B,G,Mi                          | 8,B     | 9,G     | 2,M     | 4,M     | 5,M     | 7,M     | 12,G
   4 | D     | M,B,G,Mi,D                        | 8,B     | 9,G     | 2,M     | 4,M     | 5,M     | 7,M     | 12,G
   5 | U     | M,B,G,Mi,D,U                      | 8,B     | 9,G     | 2,M     | 4,M     | 5,M     | 7,M     | 12,G
   6 | Bs    | M,B,G,Mi,D,U,Bs                   | 8,B     | 9,G     | 2,M     | 4,M     | 5,M     | 7,M     | 12,G
   7 | Mt    | M,B,G,Mi,D,U,Bs,Mt                | 8,B     | 9,G     | 2,M     | 4,M     | 5,M     | 7,M     | 12,G
```

**Least-cost paths**

```
Source: Mohakhali | Destination: Uttara      | Distance: 8 ms  | Path: Mohakhali -> Banani -> Uttara
Source: Mohakhali | Destination: Bashundhara | Distance: 9 ms  | Path: Mohakhali -> Gulshan -> Bashundhara
Source: Mohakhali | Destination: Banani      | Distance: 2 ms  | Path: Mohakhali -> Banani
Source: Mohakhali | Destination: Gulshan     | Distance: 4 ms  | Path: Mohakhali -> Gulshan
Source: Mohakhali | Destination: Mirpur      | Distance: 5 ms  | Path: Mohakhali -> Mirpur
Source: Mohakhali | Destination: Mohakhali   | Distance: 0 ms  | Path: Mohakhali
Source: Mohakhali | Destination: Dhanmondi   | Distance: 7 ms  | Path: Mohakhali -> Dhanmondi
Source: Mohakhali | Destination: Motijheel   | Distance: 12 ms | Path: Mohakhali -> Gulshan -> Motijheel
```

**Forwarding table**

```
Destination | Next hop
Uttara      | Banani
Bashundhara | Gulshan
Banani      | Banani
Gulshan     | Gulshan
Mirpur      | Mirpur
Mohakhali   | Local
Dhanmondi   | Dhanmondi
Motijheel   | Gulshan
```

### Failure Simulation (Banani–Mohakhali cut)

```
Destination | Before (ms) | After (ms) | Old hop   | New hop
Uttara      | 8           | 13         | Banani    | Gulshan
Bashundhara | 9           | 9          | Gulshan   | Gulshan
Banani      | 2           | 7          | Banani    | Gulshan
Gulshan     | 4           | 4          | Gulshan   | Gulshan
Mirpur      | 5           | 5          | Mirpur    | Mirpur
Mohakhali   | 0           | 0          | Local     | Local
Dhanmondi   | 7           | 7          | Dhanmondi | Dhanmondi
Motijheel   | 12          | 12         | Gulshan   | Gulshan
```

---

## Algorithm Details

### Dijkstra's Algorithm

The implementation follows the standard lecture notation:

- **`D(v)`:** current best known distance from the source to `v`
- **`p(v)`:** predecessor of `v` on the current least-cost path
- **`N′`:** set of routers whose minimum distance is finalized

**Steps:**

1. Initialize `D(source) = 0`, `D(v) = ∞` for all other `v`, `p(v) = None`, and `N′ = ∅`.
2. Pick the unsettled node `u` with minimum `D(u)` and add it to `N′`.
3. Relax every unsettled neighbor `v` of `u`:

   ```
   if D(u) + c(u,v) < D(v):
       D(v) = D(u) + c(u,v)
       p(v) = u
   ```

4. Repeat steps 2 and 3 until all reachable nodes are settled.

**Tie-breaking:** when a candidate path has the same cost as the current `D(v)`, the existing predecessor is kept (strict `<` comparison). Heap ties are broken alphabetically.

### Path Reconstruction

The least-cost path is rebuilt by backtracking through `p(v)` from the destination to the source, then reversing the sequence. The first router after the source is the **next hop**.

---

## Failure Simulation

The failure simulation removes a chosen link from both adjacency lists, re-runs Dijkstra from scratch, and prints a comparison table.

**Example:** cutting **Banani–Mohakhali** (2 ms)

| Destination | Latency change | New path |
|---|---|---|
| Banani | 2 ms → 7 ms (+5 ms) | `M → G → B` |
| Uttara | 8 ms → 13 ms (+5 ms) | `M → G → B → U` |
| All others | Unchanged | Unchanged |

The backbone remains fully connected.

> **Note:** The program compares two consistent graph snapshots. It assumes link detection and LSA flooding have already converged, and it does not emulate OSPF packet exchanges or measure convergence time.

---

## Project Structure

```
link-state-routing/
├── metronet.py      # Interactive Python simulator
├── README.md        # This file
└── report.pdf       # Full technical report (optional)
```

### Function Decomposition

| Function | Responsibility |
|---|---|
| `build_graph()` | Build the adjacency-list LSDB from the edge list |
| `validate_graph()` | Reject malformed, negative, non-finite or asymmetric links |
| `resolve_node()` | Case-insensitive PoP name lookup |
| `dijkstra()` | Compute `D(v)`, `p(v)`, `N′` and print each step |
| `path_to()` | Reconstruct a path by backtracking through `p(v)` |
| `next_hop()` | Return the first hop after the source |
| `show_results()` | Print distances, paths and the forwarding table |
| `remove_links()` | Apply validated cuts to a copy of the graph |
| `simulate()` | Run the before/after comparison for given cuts |
| `show_pop_menu()`, `ask_pop()`, `ask_cut()` | Numbered menu and input validation |
| `action_normal()`, `action_failure()`, `action_manual()` | Menu-driven actions |
| `main_menu()`, `main()` | Top-level menu and entry point |

---

## Complexity

Let `V` be the number of PoPs (8) and `E` the number of undirected links (13).

| Implementation | Time | Space |
|---|---|---|
| Array-based (linear scan) | O(V² + E) = O(V²) | O(V²) for cost matrix |
| Heap-based (`heapq`, this code) | O((V + E) log V) | O(V + E) |

The heap-based version scales better for larger sparse networks. For 8 PoPs, both are effectively instantaneous.

---

## References

- Dijkstra, E. W. (1959). *A note on two problems in connexion with graphs.* Numerische Mathematik, 1, 269–271. doi:10.1007/BF01386390
- Moy, J. (1998). *OSPF Version 2*, RFC 2328, Internet Engineering Task Force. doi:10.17487/RFC2328
- Hedrick, C. (1988). *Routing Information Protocol*, RFC 1058, Internet Engineering Task Force. doi:10.17487/RFC1058
- Python Software Foundation. *heapq — Heap queue algorithm.* https://docs.python.org/3/library/heapq.html
- Kurose, J. F., & Ross, K. W. (2021). *Computer Networking: A Top-Down Approach* (8th ed.). Pearson.
