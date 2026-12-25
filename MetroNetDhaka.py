"""
=====================================================================
 Run:  python metronet.py
=====================================================================
"""

import sys
from heapq import heappop, heappush
from math import inf, isfinite

# =====================================================================
# 1. NETWORK DATA
# =====================================================================

# The eight PoPs of the MetroNet Dhaka backbone.
NODES = ('Uttara', 'Bashundhara', 'Banani', 'Gulshan',
         'Mirpur', 'Mohakhali', 'Dhanmondi', 'Motijheel')

# Order in which PoPs appear in the numbered menu.
# (1 = Uttara, 2 = Bashundhara, ..., 8 = Motijheel)
MENU_ORDER = list(NODES)

# The 13 fiber links with one-way propagation latency in milliseconds.
# All links are bidirectional with equal cost in both directions.
EDGES = [
    ('Uttara', 'Bashundhara', 4), ('Uttara', 'Banani', 6),
    ('Uttara', 'Mirpur', 9), ('Bashundhara', 'Gulshan', 5),
    ('Bashundhara', 'Motijheel', 12), ('Banani', 'Gulshan', 3),
    ('Banani', 'Mohakhali', 2), ('Mirpur', 'Mohakhali', 5),
    ('Mirpur', 'Dhanmondi', 6), ('Mohakhali', 'Gulshan', 4),
    ('Mohakhali', 'Dhanmondi', 7), ('Gulshan', 'Motijheel', 8),
    ('Dhanmondi', 'Motijheel', 5),
]

# Short labels used in the iteration table so the trace fits the
# terminal and matches Table 2 of the report.
LABELS = {
    'Uttara': 'U', 'Bashundhara': 'Bs', 'Banani': 'B',
    'Gulshan': 'G', 'Mirpur': 'Mi', 'Mohakhali': 'M',
    'Dhanmondi': 'D', 'Motijheel': 'Mt',
}

# =====================================================================
# 2. GRAPH CONSTRUCTION AND VALIDATION
# =====================================================================

def build_graph():
    """
    Build the adjacency-list representation of the backbone.

    Returns:
        dict: { router : { neighbour : cost_ms, ... }, ... }
        This is the Link State Database (LSDB) every router holds
        after LSA flooding has converged.
    """
    g = {v: {} for v in NODES}
    for u, v, cost in EDGES:
        # Undirected link: equal cost in both directions.
        g[u][v] = g[v][u] = cost
    return g


def validate_graph(graph):
    """
    Validate the graph before running Dijkstra.

    Rejects:
      - non-dictionary or empty graph
      - malformed adjacency lists
      - self-loops or links to unknown nodes
      - negative, non-numeric or non-finite costs
      - asymmetric links (c(u,v) != c(v,u))

    Raises:
        ValueError: with a clear message describing the first problem.
    """
    if not isinstance(graph, dict) or not graph:
        raise ValueError('Graph must be a nonempty dictionary.')
    for u, neighbors in graph.items():
        if not isinstance(neighbors, dict):
            raise ValueError(f'Invalid adjacency list at {u}.')
        for v, w in neighbors.items():
            if v not in graph or v == u:
                raise ValueError(f'Invalid link: {u} - {v}.')
            if type(w) not in (int, float) or w < 0:
                raise ValueError(f'Invalid cost on {u} - {v}: {w!r}.')
            if isinstance(w, float) and not isfinite(w):
                raise ValueError(f'Non-finite cost on {u} - {v}.')
    # Check symmetry: c(u,v) must equal c(v,u).
    for u in graph:
        for v, w in graph[u].items():
            if graph[v].get(u) != w:
                raise ValueError(f'Asymmetric link: {u} - {v}.')


def resolve_node(name, graph):
    """
    Resolve a user-supplied PoP name (case-insensitive).

    Args:
        name  : string entered by the user.
        graph : the current topology.

    Returns:
        The canonical PoP name as stored in the graph.

    Raises:
        ValueError: if the name is unknown or ambiguous.
    """
    matches = [v for v in graph if v.casefold() == name.strip().casefold()]
    if len(matches) != 1:
        raise ValueError(f'Unknown or ambiguous PoP {name!r}. '
                         f'Choose from: {", ".join(graph)}.')
    return matches[0]


# =====================================================================
# 3. DIJKSTRA'S ALGORITHM (heap-based, lecture notation)
# =====================================================================

def dijkstra(graph, source, trace=False):
    """
    Compute single-source least-cost paths using Dijkstra's algorithm.

    Notation (as in the lecture):
        D(v) = current best known distance from source to v
        p(v) = predecessor of v on the current least-cost path
        N'   = set of routers whose minimum distance is finalized

    Algorithm:
        1. Initialize D(source) = 0, D(v) = inf for v != source,
           p(v) = None for all v, N' = empty.
        2. Repeatedly pick the unsettled node u with minimum D(u),
           add u to N', then relax every unsettled neighbour v:
               if D(u) + c(u,v) < D(v):
                   D(v) = D(u) + c(u,v)
                   p(v) = u
        3. Stop when all reachable nodes have been settled.

    Equal-cost ties:
        When a candidate path has the same cost as the current D(v),
        the existing predecessor is kept (strict '<' comparison).
        Heap ties are broken alphabetically because heapq compares
        tuples (cost, node_name) lexicographically.

    Args:
        graph  : adjacency dict (LSDB).
        source : source PoP name.
        trace  : if True, print the step-by-step iteration table.

    Returns:
        (D, p) where D is the distance dict and p the predecessor dict.
    """
    validate_graph(graph)
    if source not in graph:
        raise ValueError(f'Unknown source: {source}.')

    # --- Initialization ---
    D = dict.fromkeys(graph, inf)      # D(v) = inf for all v
    p = dict.fromkeys(graph, None)     # p(v) = undefined for all v
    N_prime = set()                    # N' = empty set
    order = []                         # settlement order (for display)
    D[source] = 0                      # D(s) = 0

    # Priority queue of (distance, node). heapq gives O(log V) push/pop.
    queue = [(0, source)]

    # Prepare column headers for the trace (exclude the source itself).
    others = [v for v in graph if v != source]
    labels = LABELS if set(graph) == set(NODES) else {v: v for v in graph}
    order_width = sum(map(len, labels.values())) + len(labels) - 1

    if trace:
        print('PoP key: ' + ', '.join(f'{a}={v}' for v, a in labels.items()))
        print('Cells: D(v),p(v); inf = unknown distance; - = no parent.')
        print(f"Step | Added | {'N-prime':<{order_width}} | " +
              ' | '.join(labels[v].rjust(7) for v in others))

    # --- Main loop ---
    while queue:
        cost, u = heappop(queue)

        # Skip stale heap entries and already-settled nodes.
        if u in N_prime or cost != D[u]:
            continue

        # Settle u: its minimum distance is now final.
        N_prime.add(u)
        order.append(u)

        # Relax every unsettled neighbour of u.
        for v, w in graph[u].items():
            if v not in N_prime:
                cand = cost + w
                # Guard against overflow for very large graphs.
                if isinstance(cand, float) and not isfinite(cand):
                    raise ValueError('Path cost overflow.')
                # Strict '<' keeps the first predecessor on equal-cost ties.
                if cand < D[v]:
                    D[v], p[v] = cand, u
                    heappush(queue, (cand, v))

        # Print the iteration table row for this step.
        if trace:
            cells = [f'{D[v]},{labels.get(p[v], "-")}'.rjust(7)
                     for v in others]
            visited = ','.join(labels[v] for v in order)
            print(f'{len(order)-1:>4} | {labels[u]:<5} | '
                  f'{visited:<{order_width}} | ' + ' | '.join(cells))

    return D, p


# =====================================================================
# 4. PATH RECONSTRUCTION, FORWARDING TABLE, LINK REMOVAL
# =====================================================================

def path_to(source, dest, D, p):
    """
    Reconstruct the least-cost path from source to dest.

    Backtracks through predecessors p(v) from dest to source, then
    reverses the sequence. Returns [] if dest is unreachable.
    """
    if D[dest] == inf:
        return []
    path = [dest]
    while path[-1] != source:
        path.append(p[path[-1]])
    return path[::-1]


def next_hop(path):
    """
    Return the first hop after the source on the given path.

    - Empty path       -> 'Unreachable'
    - Single-node path -> 'Local'  (the source itself)
    - Otherwise        -> path[1]
    """
    if not path:
        return 'Unreachable'
    return path[1] if len(path) > 1 else 'Local'


def show_results(graph, source, D, p):
    """
    Print the required output for every destination:

        Source: <source> | Destination: <dest> |
        Distance: <ms>   | Path: A -> B -> ... -> dest

    followed by the forwarding table (Destination | Next hop).
    Also prints a WARNING for any unreachable destination.
    """
    for v in graph:
        route = ' -> '.join(path_to(source, v, D, p)) or 'Unreachable'
        print(f'Source: {source} | Destination: {v} | '
              f'Distance: {D[v]} ms | Path: {route}')

    print('\nDestination | Next hop')
    for v in graph:
        print(f'{v} | {next_hop(path_to(source, v, D, p))}')

    # Explicit warning for disconnected destinations.
    missing = [v for v in graph if D[v] == inf]
    if missing:
        print('WARNING: No route to ' + ', '.join(missing))


def remove_links(graph, cuts):
    """
    Return a copy of the graph with the given links removed.

    The original graph is preserved so the baseline topology can be
    re-used. Each cut is a pair (A, B) of PoP names. The link must
    exist; otherwise ValueError is raised before any output is
    produced.
    """
    validate_graph(graph)
    updated = {u: nbrs.copy() for u, nbrs in graph.items()}
    for first, second in cuts:
        u = resolve_node(first, graph)
        v = resolve_node(second, graph)
        if v not in updated[u]:
            raise ValueError(f'Link {u} - {v} does not exist or is repeated.')
        # Remove the undirected edge from both adjacency lists.
        del updated[u][v]
        del updated[v][u]
    return updated


def simulate(graph, source, cuts):
    """
    Run the full before/after comparison for the given cuts.

    Steps:
        1. Validate and apply the cuts to a copy of the graph.
        2. Run Dijkstra on the normal topology and print the trace,
           all paths and the forwarding table.
        3. Run Dijkstra on the failed topology and print the same.
        4. Print a comparison table: Destination | Before | After |
           Old hop | New hop.
    """
    failed = remove_links(graph, cuts)   # validate cuts first

    # --- Baseline (normal topology) ---
    print('\nNORMAL TOPOLOGY')
    D, p = dijkstra(graph, source, trace=True)
    show_results(graph, source, D, p)

    # --- Post-failure topology ---
    print('\nFAILED TOPOLOGY: ' + ', '.join(f'{u} - {v}' for u, v in cuts))
    F, q = dijkstra(failed, source, trace=True)
    show_results(failed, source, F, q)

    # --- Before/after comparison ---
    print('\nDestination | Before (ms) | After (ms) | Old hop | New hop')
    for v in graph:
        old = next_hop(path_to(source, v, D, p))
        new = next_hop(path_to(source, v, F, q))
        print(f'{v} | {D[v]} | {F[v]} | {old} | {new}')


# =====================================================================
# 5. NUMBERED MENU HELPERS
# =====================================================================

def show_pop_menu(title="Available PoPs"):
    """
    Display the numbered PoP menu used at every prompt.

    Numbering is defined by MENU_ORDER so the user always sees the
    same mapping (1 = Uttara, ..., 8 = Motijheel).
    """
    print()
    print('-' * 40)
    print(f'  {title}:')
    print('-' * 40)
    for i, name in enumerate(MENU_ORDER, 1):
        print(f'    {i}. {name}')
    print('-' * 40)


def ask_pop(prompt="  Select PoP (number): "):
    """
    Ask the user to select a PoP by its menu number.

    Repeats the question until a valid number in [1, len(MENU_ORDER)]
    is entered. Returns the corresponding PoP name.
    """
    show_pop_menu()
    while True:
        raw = input(prompt).strip()
        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(MENU_ORDER):
                return MENU_ORDER[idx - 1]
            print(f'  ERROR: Enter a number 1-{len(MENU_ORDER)}.')
        else:
            print(f'  ERROR: Enter a number 1-{len(MENU_ORDER)}.')


def ask_cut():
    """
    Ask for the two endpoints of the link to cut.

    Each endpoint is selected via the numbered menu (two separate
    prompts, never "two codes on one line"). Validates:
        - the two PoPs are different
        - a direct physical link exists between them
    Re-asks until a valid link is given.
    """
    print('\n  FIRST PoP of the link to cut:')
    u = ask_pop("  Select first PoP (number): ")
    print('\n  SECOND PoP of the link to cut:')
    v = ask_pop("  Select second PoP (number): ")
    while v == u:
        print('  ERROR: The two PoPs must be different. Pick again.')
        v = ask_pop("  Select second PoP (number): ")
    g = build_graph()
    if v not in g[u]:
        print(f'  ERROR: No direct link between {u} and {v}. Try again.')
        return ask_cut()
    return u, v


# =====================================================================
# 6. MENU-DRIVEN ACTIONS
# =====================================================================

def action_normal():
    """Menu option 1: run Dijkstra on the normal topology."""
    print('\n  >>> RUN DIJKSTRA — select source PoP')
    source = ask_pop("  Select source PoP (number): ")
    graph = build_graph()
    print('\nNORMAL TOPOLOGY')
    D, p = dijkstra(graph, source, trace=True)
    show_results(graph, source, D, p)
    input('\n  Press Enter to continue...')


def action_failure():
    """Menu option 2: cut one link and compare before/after."""
    print('\n  >>> FAILURE SIMULATION — select source PoP first')
    source = ask_pop("  Select source PoP (number): ")
    graph = build_graph()
    # Compute baseline silently; it will be printed inside simulate().
    D, p = dijkstra(graph, source, trace=False)
    print('\n  Now choose the link to CUT:')
    u, v = ask_cut()
    print(f'\n  >>> Link CUT: {u} <-> {v}')
    simulate(graph, source, [(u, v)])
    input('\n  Press Enter to continue...')


def action_manual():
    """Menu option 3: compact table suitable for copying to the report."""
    print('\n  >>> MANUAL DIJKSTRA TABLE — select source PoP')
    source = ask_pop("  Select source PoP (number): ")
    graph = build_graph()
    D, p = dijkstra(graph, source, trace=True)
    print('\nShortest distances:')
    for v in graph:
        path = path_to(source, v, D, p)
        if path:
            print(f'  {v:<14} {D[v]:>3} ms   ' + ' -> '.join(path))
    input('\n  Press Enter to continue...')


# =====================================================================
# 7. MAIN MENU AND ENTRY POINT
# =====================================================================

def main_menu():
    """
    Display the top-level menu and dispatch the chosen action.

    Loops until the user chooses Exit (option 4).
    """
    while True:
        print()
        print('=' * 55)
        print('  METRONET DHAKA — LINK STATE ROUTING SIMULATOR')
        print('=' * 55)
        print('  1.  Run Dijkstra (normal topology)')
        print('  2.  Failure simulation (cut a link)')
        print('  3.  Manual Dijkstra table')
        print('  4.  Exit')
        print('-' * 55)
        choice = input('  Select option (1-4): ').strip()

        if choice == '1':
            action_normal()
        elif choice == '2':
            action_failure()
        elif choice == '3':
            action_manual()
        elif choice == '4':
            print('\n  Goodbye!\n')
            sys.exit(0)
        else:
            print('  ERROR: Invalid choice. Enter 1-4.')


def main():
    """
    Program entry point.

    Exit codes:
        0 : completed successfully
        1 : user cancelled input (Ctrl+C / EOF)
        2 : invalid graph or invalid command-line state
    """
    try:
        main_menu()
    except (EOFError, KeyboardInterrupt):
        print('\n  Input cancelled. Goodbye!')
        return 1
    except ValueError as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())