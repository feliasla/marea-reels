"""Pull Reels insights for posts of the last 10 days -> state/metrics.json (avg views per source video)."""
import os, sys, json, glob, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
from ig import insights

def main():
    cut = (dt.date.today() - dt.timedelta(days=10)).isoformat()
    per, posts = {}, []
    for p in sorted(glob.glob(f'{ROOT}/state/queue/*.json')):
        if os.path.basename(p)[:10] < cut: continue
        Q = json.load(open(p))
        for it in Q['items']:
            if it.get('media_id'):
                m = insights(it['media_id']); it['insights'] = m
                posts.append({'date': Q['date'], 'time': it['time'], 'id': it['id'], 'kind': it['kind'], 'variant': it.get('variant'), **m})
                if isinstance(m.get('views'), (int, float)): per.setdefault(it['id'], []).append(m['views'])
        json.dump(Q, open(p, 'w'), ensure_ascii=False, indent=1)
    out = {k: {'avg_views': sum(v) / len(v), 'n': len(v), 'max': max(v)} for k, v in per.items()}
    json.dump(out, open(f'{ROOT}/state/metrics.json', 'w'), indent=1)
    json.dump(posts, open(f'{ROOT}/state/posts_last10d.json', 'w'), ensure_ascii=False, indent=1)
    print(len(posts), 'posts medidos')

if __name__ == '__main__':
    main()
