import pandas as pd
from src.graph_analysis import (
    build_flow_graph, trace_fund_flow, detect_peel_chain, 
    detect_all_peel_chains, detect_fan_out_fan_in, common_input_clustering,
    graph_to_dict, extract_trace_subgraph
)


def test_union_find_clustering():
    tx_inputs = pd.DataFrame({
        'tx_hash': ['tx1', 'tx1', 'tx2', 'tx2'],
        'address': ['addr1', 'addr2', 'addr2', 'addr3']
    })
    clusters = common_input_clustering(tx_inputs)
    assert clusters['addr1'] == clusters['addr2']
    assert clusters['addr2'] == clusters['addr3']


def test_build_and_trace_graph():
    tx_df = pd.DataFrame({
        'from_address': ['A', 'B', 'C'],
        'to_address': ['B', 'C', 'D'],
        'amount': [10.0, 9.0, 8.0],
        'timestamp': [100, 200, 300],
        'chain': ['BTC', 'BTC', 'BTC'],
        'tx_hash': ['tx1', 'tx2', 'tx3']
    })

    G = build_flow_graph(tx_df)
    assert G.number_of_nodes() == 4
    assert G.number_of_edges() == 3

    traces = trace_fund_flow(G, seed_address='A', min_amount=1.0, max_depth=3)
    assert len(traces) == 3
    assert traces[0]['from_address'] == 'A'
    assert traces[0]['to_address'] == 'B'


def test_detect_peel_chain():
    # Build synthetic peel chain A -> B (9.0 main, 1.0 peel), B -> C (8.0 main, 1.0 peel), C -> D (7.0 main, 1.0 peel)
    tx_df = pd.DataFrame({
        'from_address': ['A', 'A', 'B', 'B', 'C', 'C'],
        'to_address': ['B', 'X1', 'C', 'X2', 'D', 'X3'],
        'amount': [9.0, 1.0, 8.0, 1.0, 7.0, 1.0],
        'timestamp': [10, 10, 20, 20, 30, 30],
        'chain': ['BTC']*6,
        'tx_hash': [f'tx{i}' for i in range(6)]
    })

    G = build_flow_graph(tx_df)
    chains = detect_peel_chain(G, start_node='A', min_length=3, max_peel_ratio=0.35)
    assert len(chains) == 1
    assert chains[0]['length'] == 3
    assert chains[0]['total_peeled_amount'] == 3.0


def test_fan_out_fan_in():
    tx_df = pd.DataFrame({
        'from_address': ['Source']*5 + ['A', 'B', 'C', 'D', 'E'],
        'to_address': ['D1', 'D2', 'D3', 'D4', 'D5'] + ['Sink']*5,
        'amount': [1.0]*10,
        'timestamp': [100]*10,
        'chain': ['BTC']*10,
        'tx_hash': [f'tx{i}' for i in range(10)]
    })
    G = build_flow_graph(tx_df)
    results = detect_fan_out_fan_in(G, min_fan_degree=4)

    assert len(results['fan_out']) >= 1
    assert results['fan_out'][0]['address'] == 'Source'

    assert len(results['fan_in']) >= 1
    assert results['fan_in'][0]['address'] == 'Sink'


def test_advanced_trace_and_subgraph_extraction():
    tx_df = pd.DataFrame({
        'from_address': ['A', 'B', 'C'],
        'to_address': ['B', 'C', 'D'],
        'amount': [10.0, 5.0, 5.0],
        'timestamp': [100, 200, 300],
        'chain': ['BTC']*3,
        'tx_hash': ['tx1', 'tx2', 'tx3']
    })
    G = build_flow_graph(tx_df)

    res = trace_fund_flow(G, seed_address='A', min_amount=1.0, max_depth=3, include_subgraph=True)
    assert "traces" in res
    assert "subgraph" in res
    assert "graph_dict" in res
    assert res["graph_dict"]["summary"]["node_count"] == 4
    assert res["graph_dict"]["summary"]["edge_count"] == 3


def test_directional_and_temporal_tracing():
    tx_df = pd.DataFrame({
        'from_address': ['X', 'Y', 'Target', 'Target'],
        'to_address': ['Target', 'Target', 'Z1', 'Z2'],
        'amount': [5.0, 10.0, 8.0, 7.0],
        'timestamp': [50, 60, 100, 110],
        'chain': ['ETH']*4,
        'tx_hash': [f'tx{i}' for i in range(4)]
    })
    G = build_flow_graph(tx_df)

    # Test backward tracing from Target
    b_traces = trace_fund_flow(G, seed_address='Target', direction='backward')
    assert len(b_traces) == 2
    from_addrs = [t['from_address'] for t in b_traces]
    assert 'X' in from_addrs and 'Y' in from_addrs

    # Test bidirectional tracing
    bi_traces = trace_fund_flow(G, seed_address='Target', direction='bidirectional')
    assert len(bi_traces) >= 4
    dirs = set(t['direction'] for t in bi_traces)
    assert 'forward' in dirs and 'backward' in dirs


def test_detect_all_peel_chains_and_subgraph():
    tx_df = pd.DataFrame({
        'from_address': ['P1', 'P1', 'P2', 'P2', 'P3', 'P3'],
        'to_address': ['P2', 'Leaf1', 'P3', 'Leaf2', 'P4', 'Leaf3'],
        'amount': [9.0, 1.0, 8.0, 1.0, 7.0, 1.0],
        'timestamp': [10, 10, 20, 20, 30, 30],
        'chain': ['BTC']*6,
        'tx_hash': [f'tx{i}' for i in range(6)]
    })
    G = build_flow_graph(tx_df)

    all_peel = detect_all_peel_chains(G, min_length=3, max_peel_ratio=0.35, include_subgraph=True)
    assert len(all_peel) >= 1
    chain = all_peel[0]
    assert chain['start_address'] == 'P1'
    assert chain['length'] == 3
    assert 'graph_dict' in chain
    assert chain['graph_dict']['summary']['node_count'] == 7


def test_gini_and_hhi_fan_metrics():
    tx_df = pd.DataFrame({
        'from_address': ['Dispatcher']*5,
        'to_address': ['U1', 'U2', 'U3', 'U4', 'U5'],
        'amount': [2.0, 2.0, 2.0, 2.0, 2.0],  # Equal dispersion -> Gini = 0.0
        'timestamp': [100]*5,
        'chain': ['USDT']*5,
        'tx_hash': [f'tx{i}' for i in range(5)]
    })
    G = build_flow_graph(tx_df)
    res = detect_fan_out_fan_in(G, min_fan_degree=4, include_subgraphs=True)

    assert len(res['fan_out']) == 1
    fo = res['fan_out'][0]
    assert fo['address'] == 'Dispatcher'
    assert fo['gini_coefficient'] == 0.0
    assert 'graph_dict' in fo
    assert fo['graph_dict']['summary']['node_count'] == 6

