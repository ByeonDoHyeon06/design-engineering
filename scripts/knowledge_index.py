#!/usr/bin/env python3
"""Knowledge Retrieval 2.0: offline concept expansion + FTS + weighted char-grams,
plus optional *local* sentence-embedding reranking (no implicit model downloads).

Inclusion in a verified search requires an explicit reviewed claim linked in the
card body and a reverified source, never an ID prefix. A claim's publication
verification does NOT establish its transfer to a particular interface.
"""
import argparse, hashlib, json, math, re, sqlite3
from collections import Counter
from pathlib import Path
from query_understanding import ROOT, analyze, norm
from knowledge_documents import document_paths, records

def _default_index():
    import os
    if os.environ.get("DE_CACHE_HOME"):
        return Path(os.environ["DE_CACHE_HOME"]).expanduser() / "knowledge.sqlite"
    # Wheels and managed Agent Plugins can be installed read-only.
    plugin = ROOT.parent.name == "skills" and (ROOT.parent.parent / "plugin.json").is_file()
    if ROOT.name == "_bundled" or plugin:
        if os.environ.get("XDG_CACHE_HOME"):
            base = Path(os.environ["XDG_CACHE_HOME"])
        elif os.name == "nt" and os.environ.get("LOCALAPPDATA"):
            base = Path(os.environ["LOCALAPPDATA"])
        else:
            base = Path.home() / ".cache"
        return base / "design-engineering" / "knowledge.sqlite"
    return ROOT / ".cache" / "knowledge.sqlite"


INDEX=_default_index()
CAT=ROOT/'knowledge/catalog.json'
CLAIMS=ROOT/'knowledge/claims.json'
SOURCES=ROOT/'knowledge/sources.json'


def db_open(path=INDEX):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    return sqlite3.connect(path)


def _load_registry(root):
    # de check reports malformed documents without blocking unrelated search.
    cats=records(root, errors=[])
    claims={c['id']:c for c in json.loads((root/'knowledge/claims.json').read_text(encoding='utf-8'))['claims']}
    sources={s['id']:s for s in json.loads((root/'knowledge/sources.json').read_text(encoding='utf-8'))['records']}
    return cats,claims,sources


def _claim_ids(body):
    match=re.search(r'\*\*Verified claim IDs?:\*\*\s*([^\n]+)',body,flags=re.I)
    return re.findall(r'\bVC\d+\b',match.group(1)) if match else []


def _proof_for_card(row, body, claims, sources):
    ids=[]; issues=[]
    for cid in _claim_ids(body):
        c=claims.get(cid)
        if not c:
            issues.append('unregistered claim '+cid);continue
        sid=c.get('source_id')
        if sid not in row.get('source_ids',[]):
            issues.append('source mismatch '+cid);continue
        if not sources.get(sid,{}).get('reverified_at'):
            issues.append('unreverified source '+cid);continue
        ids.append(cid)
    return ids,issues


def _signature(root):
    paths=[root/'knowledge/catalog.json',root/'knowledge/claims.json',root/'knowledge/sources.json',root/'knowledge/concepts.json']
    governance=root/'knowledge/governance.json'
    if governance.is_file():paths.append(governance)
    cat=json.loads(paths[0].read_text(encoding='utf-8'))['records']
    paths.extend(sorted({root/r['path'] for r in cat} | set(document_paths(root))))
    h=hashlib.sha256(b'documents-v1')
    # Cheap cache-invalidating fingerprint; this is not a security digest of sources.
    # Knowledge ingestion independently validates source-document SHA-256.
    for path in paths:
        h.update(str(path.relative_to(root)).encode()); h.update(b'\0')
        try:
            st=path.lstat();h.update(f'{st.st_mode}:{st.st_size}:{st.st_mtime_ns}:{st.st_ctime_ns}'.encode())
        except FileNotFoundError:h.update(b'[missing]')
    return h.hexdigest()


def rebuild(db_path=INDEX,root=ROOT):
    root=Path(root);db_path=Path(db_path)
    cards,claims,sources=_load_registry(root)
    if db_path.exists():db_path.unlink()
    db=db_open(db_path)
    try:
        db.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, title TEXT, path TEXT, kind TEXT, source_ids TEXT, claim_ids TEXT, body TEXT, hints TEXT, verification_issues TEXT)')
        db.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)')
        try:
            db.execute("CREATE VIRTUAL TABLE card_fts USING fts5(id UNINDEXED, title, body, hints, tokenize='trigram')")
            tokenizer='trigram'
        except sqlite3.OperationalError:
            db.execute('CREATE VIRTUAL TABLE card_fts USING fts5(id UNINDEXED, title, body, hints)')
            tokenizer='unicode61'
        for row in cards:
            path=root/row['path']
            if path.is_symlink() or not path.is_file():continue
            body=path.read_text(encoding='utf-8')
            hints='\n'.join(row.get('queries',[])+row.get('signals',[]))
            claim_ids,issues=_proof_for_card(row,body,claims,sources)
            db.execute('INSERT INTO cards VALUES(?,?,?,?,?,?,?,?,?)',
                (row['id'],row['title'],row['path'],row['kind'],json.dumps(row.get('source_ids',[])),
                 json.dumps(claim_ids),body,hints,json.dumps(issues)))
            db.execute('INSERT INTO card_fts(id,title,body,hints) VALUES(?,?,?,?)',
                (row['id'],row['title'],body,hints))
        db.execute('INSERT INTO meta VALUES (?,?)',('signature',_signature(root)))
        db.execute('INSERT INTO meta VALUES (?,?)',('tokenizer',tokenizer))
        db.commit()
        return {'indexed':db.execute('SELECT COUNT(*) FROM cards').fetchone()[0],
                'verified_claim_linked':db.execute("SELECT COUNT(*) FROM cards WHERE claim_ids != '[]'").fetchone()[0],
                'tokenizer':tokenizer,'signature':'stat-metadata-cache-fingerprint'}
    finally:db.close()


def _grams(text,n=3):
    text=norm(text)
    return Counter(text[i:i+n] for i in range(len(text)-n+1) if not text[i:i+n].isspace())


def _similarities(query, documents):
    # Character n-gram TF-IDF cosine is a local *lexical resemblance* signal,
    # not a substitute for cross-lingual sentence embeddings.
    corpus=[_grams(x) for x in documents]
    q=_grams(query)
    df=Counter(k for grams in corpus for k in grams)
    total=len(corpus)
    def vector(grams):
        return {k:(1+math.log(n))*math.log(1+(total+1)/(df.get(k,0)+1)) for k,n in grams.items()}
    vq=vector(q);qnorm=math.sqrt(sum(v*v for v in vq.values())) or 1
    result=[]
    for grams in corpus:
        v=vector(grams);den=qnorm*(math.sqrt(sum(z*z for z in v.values())) or 1)
        result.append(sum(vq.get(k,0)*z for k,z in v.items())/den)
    return result


def _semantic_weights(scores):
    """Reward distinctive matches, not a model's absolute cosine baseline."""
    import statistics
    center = statistics.median(scores)
    spread = max(statistics.pstdev(scores), 0.01)
    return [min(1.0, max(0.0, (value - center) / spread - 1.0) / 2) for value in scores]


def _fts(db,terms,top=100):
    tokens=[]
    for term in terms:
        for tok in re.findall(r'[\w가-힣]+',str(term).casefold()):
            if len(tok)>=3 and tok not in tokens:tokens.append(tok)
    if not tokens:return {}
    expr=' OR '.join('"'+t.replace('"','')+'"' for t in tokens[:28])
    try:
        return {id_:index for index,(id_,_) in enumerate(db.execute(
            'SELECT id,bm25(card_fts) FROM card_fts WHERE card_fts MATCH ? ORDER BY bm25(card_fts) LIMIT ?',
            (expr,top)).fetchall())}
    except sqlite3.OperationalError:return {}


def search(q,top=5,db_path=INDEX,root=ROOT,verified_only=False,embedding_model=None,semantic_scores=None,relative_cutoff=0.20,include_inactive=False):
    if not 0 <= relative_cutoff <= 1:raise ValueError('relative_cutoff must be between 0 and 1')
    if not str(q).strip():return []
    root=Path(root);db_path=Path(db_path)
    if not db_path.exists():rebuild(db_path,root)
    db=db_open(db_path)
    try:
        meta=dict(db.execute('SELECT key,value FROM meta').fetchall())
        if meta.get('signature')!=_signature(root):
            db.close();rebuild(db_path,root);db=db_open(db_path)
        entries=db.execute('SELECT id,title,path,kind,source_ids,claim_ids,body,hints,verification_issues FROM cards ORDER BY rowid').fetchall()
        if not entries:return []
        analysis=analyze(q,root/'knowledge/concepts.json')
        if analysis['missing_context']:
            return []
        focused = any(c.get('context_matched') for c in analysis['concepts'])
        expansions=analysis['expansions']
        fts=_fts(db,[q]+expansions[:14])
        docs=[f'{row[1]} {row[1]} {row[7]} {row[6][:2200]}' for row in entries]
        char=_similarities(q+' '+' '.join(expansions[:10]),docs)
        # A concept hint alone may be accidental (e.g. Korean '구조' in geology).
        # Require independent direct query support for generic concept cues.
        qgrams=_grams(q)
        qgram_total=sum(qgrams.values()) or 1
        embed = list(semantic_scores) if semantic_scores is not None else None
        if embed is None and embedding_model:
            from knowledge_embeddings import similarities
            embed = similarities(q, entries, embedding_model, db_path)
        if embed is not None and len(embed) != len(entries):
            raise ValueError("Embedding score length mismatch.")
        weights = _semantic_weights(embed) if embed is not None else [0.0] * len(entries)
        # Near ties on weak queries are common for multilingual encoders.
        # Only a clear winner can introduce a new result without lexical support.
        winner = None
        if embed is not None and len(entries) > 1 and not verified_only and not analysis['concepts']:
            from heapq import nlargest
            first, second = nlargest(2, range(len(entries)), key=embed.__getitem__)
            if weights[first] >= .5 and embed[first] >= .5 and embed[first] - embed[second] >= .01:
                winner = first
        # Short, ambiguous requests and unrelated physical movement often have
        # high cosine scores. Require task context before semantic-only recall.
        semantic_context = bool(re.search(
            r"(?<!\w)(?:화면|드래그|스크롤|제스처|버튼|클릭|메모|필터|이력(?!서)|탭을|레이아웃|모달|입력|"
            r"손가락을? 떼|ui\b|ux\b|interface\b|gesture\b|screen\b|form\b|button\b|dialog\b)", norm(q)))
        normalized = norm(q)
        direct_tokens = [x for x in normalized.split() if len(x) >= 2]
        sources={s['id']:s for s in json.loads((root/'knowledge/sources.json').read_text(encoding='utf-8'))['records']}
        claims={c['id']:c for c in json.loads((root/'knowledge/claims.json').read_text(encoding='utf-8'))['claims']}
        gov_file=root/'knowledge/governance.json'
        lifecycle=json.loads(gov_file.read_text(encoding='utf-8')).get('status_overrides',{}) if gov_file.is_file() else {}
        res=[]
        for i,row in enumerate(entries):
            id_,title,path,kind,src_json,claim_json,body,hints,issue_json=row
            claim_ids=json.loads(claim_json);issues=json.loads(issue_json)
            lifecycle_status=lifecycle.get('method:'+id_,{}).get('status','active')
            if not include_inactive and lifecycle_status in ('superseded','archived'):continue
            if verified_only and not claim_ids:continue
            concept_matches=[(c,pos) for c in analysis['concepts'] for pos,card_id in enumerate(c['cards']) if card_id==id_]
            # When only implementation guidance matches a specific feedback
            # concept, verified-only must not backfill incidental body matches.
            if verified_only and focused and not concept_matches:
                continue
            conceptual=sum((2.2*c['strength'])/(2+pos) for c,pos in concept_matches)
            fts_score=1.3/(2+fts[id_]) if id_ in fts else 0
            char_score=char[i]*1.6
            exact = kind == 'GUIDANCE' and normalized in {norm(t) for t in [title, *hints.splitlines()]}
            semantic_hit = (i == winner and len(direct_tokens) >= 2 and
                            (semantic_context or (kind == 'GUIDANCE' and len(direct_tokens) >= 3)))
            meta_norm=norm(title+' '+hints)
            direct_score=min(1.5,sum(0.15 for tok in direct_tokens if tok in meta_norm))
            strong_meta_hits=sum(1 for tok in set(direct_tokens)
                                 if len(tok)>=3 and tok in meta_norm)
            meta_grams=_grams(meta_norm)
            raw_overlap=sum(min(count,meta_grams.get(gram,0))
                            for gram,count in qgrams.items())/qgram_total
            domain_anchor=any(c.get('has_domain_anchor',False) for c,_ in concept_matches)
            # A highly specific token occurring literally in a card body is a
            # valid retrieval signal, even if it is not indexed as a concept.
            literal_body_hit=any(len(tok)>=5 and tok in norm(body) for tok in direct_tokens)
            lexical = conceptual + fts_score + char_score + direct_score + (4 if exact else 0)
            # Keep incidental body matches weak. Prefer direct recall when available.
            embedding_score = weights[i] * (0.8 if semantic_hit and not concept_matches
                                             else min(0.5, 0.15 * lexical))
            score = lexical + embedding_score
            if not concept_matches and id_ not in fts and char[i]<0.12 and not (semantic_hit or exact):continue
            if score<0.14:continue
            # No evidence of a design task? Abstain instead of filling top-N
            # with cards connected only through generic words and expansions.
            if not domain_anchor and not literal_body_hit and strong_meta_hits<2 and raw_overlap<0.16 and not (semantic_hit or exact):continue
            details=[]
            for cid in claim_ids:
                cl=claims.get(cid)
                if cl:
                    details.append({'id':cid,'source_id':cl['source_id'], 'evidence_type':cl.get('evidence_type'),
                                    'source_supported_summary':cl.get('source_supported_summary'),
                                    'verification_basis':cl.get('verification_basis'),
                                    'source_scope':cl.get('source_scope'),
                                    'do_not_infer':cl.get('do_not_infer')})
            inactive_provenance=any(
                lifecycle.get('source:'+item['source_id'],{}).get('status') in ('archived','superseded')
                for item in details)
            if verified_only and inactive_provenance and not include_inactive:
                continue
            status=('authored_guidance' if kind == 'GUIDANCE' else
                    'source_claims_checked_inactive_provenance' if inactive_provenance
                    else 'source_claims_checked' if details and not issues
                    else 'no_explicit_reviewed_claim_link')
            res.append({'id':id_,'title':title,'path':path,'kind':kind,'source_ids':json.loads(src_json),
                        'verified_claim_ids':claim_ids,'verified_claims':details,
                        'evidence_status':status,'lifecycle_status':lifecycle_status,'source_context':[
                            {'id':sid,'type':sources.get(sid,{}).get('type'),
                             'access_level':sources.get(sid,{}).get('access_level'),
                             'reverified_at':sources.get(sid,{}).get('reverified_at'),
                             'lifecycle_status':lifecycle.get('source:'+sid,{}).get('status','active'),
                             'review_due':lifecycle.get('source:'+sid,{}).get('review_due')}
                            for sid in json.loads(src_json)],
                        'score':round(score,5),
                        'why_matched':{'concepts':[c['id'] for c,_ in concept_matches],
                                       'domain_anchor':domain_anchor,
                                       'raw_metadata_overlap':round(raw_overlap,3),
                                       'fts':id_ in fts,'character_similarity':round(char[i],3),
                                       'local_embeddings':embed is not None,
                                       'semantic_similarity':round(float(embed[i]),4) if embed is not None else None,
                                       'semantic_boost':round(embedding_score,4)}})
            interpretations = [
                {'concept':c['id'], 'matched_cues':c['matched'], **c['interpretation']}
                for c,_ in concept_matches if 'interpretation' in c]
            if interpretations:
                res[-1]['why_matched']['interpretations'] = interpretations
        res.sort(key=lambda r:(-r['score'],r['id']))
        # Query-relative noise suppression, NOT calibrated relevance or evidence quality.
        # Only apply if one result has a strong lexical/conceptual match.
        # Keep --relative-cutoff 0 for diagnostics and broad recall.
        if res and relative_cutoff and res[0]['score']>=2.0:
            threshold=res[0]['score']*relative_cutoff
            res=[r for r in res if r['score']>=threshold]
        return res[:max(1,top)]
    finally:db.close()


def rank(query, catalog=None, verified_only=False):
    """Catalog-enriched local results (used by optional external metadata selector)."""
    results = search(query, top=38, verified_only=verified_only)
    if catalog is None:
        catalog = {'records': records(ROOT)}
    by_id = {r['id']: r for r in catalog['records']}
    return [dict(by_id[r['id']], **{k: v for k, v in r.items()
                                    if k not in by_id[r['id']]})
            for r in results if r['id'] in by_id]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('rebuild');a=sub.add_parser('search')
    a.add_argument('query');a.add_argument('--top',type=int,default=5);a.add_argument('--json',action='store_true')
    a.add_argument('--verified-only',action='store_true',help='Requires explicit claim linked to verified source, not card ID prefix')
    a.add_argument('--embedding-model',help='Optional already-downloaded LOCAL sentence-transformers model directory')
    a.add_argument('--include-inactive',action='store_true',help='Include superseded/archived cards for audits; default excludes them')
    a.add_argument('--relative-cutoff',type=float,default=0.20,
                   help='Query-relative weak-match suppression when best score >= 2; 0 disables it. Heuristic, not probability.')
    opts=p.parse_args()
    if opts.cmd=='rebuild':print(json.dumps(rebuild(),ensure_ascii=False))
    else:
        results=search(opts.query,opts.top,verified_only=opts.verified_only,embedding_model=opts.embedding_model,relative_cutoff=opts.relative_cutoff,include_inactive=opts.include_inactive)
        if opts.json:print(json.dumps(results,ensure_ascii=False,indent=2))
        else:
            for r in results:
                print(f"{r['id']} [{r['evidence_status']}] score={r['score']}: {r['title']}  {r['path']}")
            if not results:print('No matching evidence found; refine question or use opt-in Gemini after permission.')
if __name__=='__main__':main()
