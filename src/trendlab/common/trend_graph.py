# -*- coding: utf-8 -*-
"""กราฟความสัมพันธ์จาก triplet (สาย 3 สายเดิม) - ใช้ต่อในรายงาน (ชื่อแสดงของเทรนด์รอบเก่า)

แยกออกจาก common/bootstrap.py (restructure Phase 3, 2026-11-30) - ย้ายโค้ดมาตรงตัว ; bootstrap ยัง re-export ชื่อเดิมทั้งหมด
"""


def _normalize_entity(name):
    """🆕 (2026-09-12, audit M2) normalize entity ที่สะกดต่างกันเล็กน้อย (เช่น "ceramide"/"ceramides")
    ให้รวม node เดียวกันก่อนทำ community detection - heuristic เบาๆ ไม่พึ่ง NLP library ใหม่ (ไม่มี
    nltk/spacy ติดตั้งอยู่): lowercase + ตัด plural suffix แบบอนุรักษ์นิยม (ยกเว้นคำที่ลงท้าย
    ss/us/is/ous ที่มักไม่ใช่พหูพจน์จริง เช่น "gas", "virus", "analysis")"""
    s = str(name).strip().lower()
    if len(s) >= 4 and s.endswith("s") and not s.endswith(("ss", "us", "is", "ous")):
        s = s[:-1]
    return s


def build_trend_graph(triplets, n_consensus_runs=20, consensus_threshold=0.5, base_seed=42):
    """🆕 (2026-09-12, audit M2) เหมือน tf.build_trend_graph() แต่แก้ 2 จุดที่ทำให้คลัสเตอร์ไม่เสถียร:

    1. **Entity normalization** - เดิมใช้ entity string ดิบเป็น node ตรงๆ ทำให้ "ceramide"/"ceramides"
       กลายเป็นคนละ node ทั้งที่ควรนับรวมกัน - normalize ก่อนสร้าง node (ดู _normalize_entity ด้านบน)
       เก็บรูปแบบดั้งเดิมที่พบบ่อยสุดไว้แสดงผล (ไม่ใช้รูปแบบที่ normalize แล้วโชว์ตรงๆ เพราะอ่านไม่เป็น
       ธรรมชาติ)

    2. **Consensus clustering** - เดิมเรียก `nx_community.louvain_communities(G)` ไม่ fix seed เลย ทำให้
       รันซ้ำด้วย triplets ชุดเดียวกันเป๊ะได้คลัสเตอร์/ชื่อเทรนด์ไม่ซ้ำเดิมเลย (เทสจริง: รันสาย Paper ซ้ำ
       หัวข้อเดิม pool ขนาดเท่าเดิม (106) ชื่อเทรนด์ตรงกับรอบก่อน 0/5) - แก้ด้วยการรัน Louvain
       `n_consensus_runs` ครั้ง (default 20) ด้วย seed ต่างกัน นับว่าแต่ละคู่ node ที่มี edge ถึงกันอยู่
       กลุ่มเดียวกันกี่ครั้ง แล้วสร้าง "consensus graph" ที่เก็บเฉพาะคู่ที่อยู่กลุ่มเดียวกัน
       >= `consensus_threshold` (default 50%) ของรอบทั้งหมด - คลัสเตอร์สุดท้าย = connected component
       ของ consensus graph นี้ (node ที่จับกลุ่มไม่แน่นอนข้าม seed จะหลุดออกมาเป็น singleton แทนที่จะถูก
       บังคับรวมเข้ากลุ่มใดกลุ่มหนึ่งแบบสุ่ม)

    คืนค่ารูปแบบเดียวกับ tf.build_trend_graph() ทุกประการ (G, list ของ list คำ) - เรียกแทนที่
    `tf.build_trend_graph()` ได้ตรงๆ ไม่ต้องแก้โค้ดอื่นที่ใช้ผลลัพธ์
    """
    import networkx as nx
    from collections import defaultdict
    from networkx.algorithms import community as nx_community

    G = nx.Graph()
    display_counts = defaultdict(lambda: defaultdict(int))  # normalized -> {original_form: count}

    for triplet in triplets:
        if len(triplet) != 3:
            continue
        subj_raw, rel, obj_raw = triplet
        subj, obj = _normalize_entity(subj_raw), _normalize_entity(obj_raw)
        display_counts[subj][str(subj_raw).strip()] += 1
        display_counts[obj][str(obj_raw).strip()] += 1

        for node in [subj, obj]:
            if not G.has_node(node):
                G.add_node(node, count=1, label="Entity")
            else:
                G.nodes[node]['count'] += 1

        if G.has_edge(subj, obj):
            G[subj][obj]['weight'] += 1
        else:
            G.add_edge(subj, obj, relation=rel, weight=1)

    if len(G.nodes) == 0:
        return G, []

    co_occurrence = defaultdict(int)
    for i in range(n_consensus_runs):
        communities_i = nx_community.louvain_communities(G, seed=base_seed + i)
        node_to_comm = {}
        for ci, comm in enumerate(communities_i):
            for node in comm:
                node_to_comm[node] = ci
        for u, v in G.edges():
            if node_to_comm.get(u) == node_to_comm.get(v):
                co_occurrence[(u, v)] += 1

    consensus_G = nx.Graph()
    consensus_G.add_nodes_from(G.nodes())
    for (u, v), count in co_occurrence.items():
        if count / n_consensus_runs >= consensus_threshold:
            consensus_G.add_edge(u, v, weight=count / n_consensus_runs)

    communities = list(nx.connected_components(consensus_G))

    # แปลง node ที่ normalize แล้วกลับเป็นรูปแบบดั้งเดิมที่พบบ่อยสุด ก่อนคืนค่า (ให้อ่านเป็นธรรมชาติ
    # เหมือนเดิม - caller ทั้งหมดใช้ค่านี้แค่แสดงผล/ป้อน LLM ไม่ได้ผูกกับ node key ของ G โดยตรง)
    display_map = {norm: max(counts.items(), key=lambda kv: kv[1])[0] for norm, counts in display_counts.items()}
    communities_display = [[display_map.get(n, n) for n in comm] for comm in communities]

    return G, communities_display
