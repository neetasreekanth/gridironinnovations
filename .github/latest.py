import json, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

FEEDS = {
    'if': 'channel_id=UCSK7Wg-KdLMJKnKltVT7Agg',
    'og': 'channel_id=UC8zkG_RahgwuSPBHLIBGnAA',
    'golf': 'channel_id=UCjx2WMa005Avcttt9Uam-3Q',
    'tws': 'playlist_id=PLVOYVYvVD9YI',
    'sfh': 'playlist_id=PLihC6TAafKWcDbvIlAMc87HibcOlDYf8c',
    'ipwt': 'playlist_id=PLbMWADTq4QL4',
}
# last resort only, used when the feed, the page and the live site all fail
SEED = {
    'if': {'id': 'QN4DBgAJ-sM', 'title': 'Cris Carter Compares Jahmyr Gibbs to Barry Sanders'},
    'og': {'id': 'AbHPlnMl3HA', 'title': 'The Cowboys Have Reached Certified Clown Status'},
    'golf': {'id': '7TDMb_7OQqU', 'title': 'Former LIV Golfers Are Playing Better Now That They Have to Earn Their Way Back'},
    'tws': {'id': 'MwhEHtVke10', 'title': 'Jon Rahm and Bryson DeChambeau Could Be Back on the PGA Tour in 2027'},
    'sfh': {'id': 'qfUULgyZ_eg', 'title': "The Chiefs Have Taken America's Team From the Cowboys"},
    'ipwt': {'id': 'USlcQyltj2g', 'title': 'NFL Hall of Famers 3v3 Scramble (Funniest Match Ever)'},
}
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
HEAD = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36', 'Accept-Language': 'en-US,en;q=0.9'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=20).read()


def from_feed(q):
    root = ET.fromstring(get('https://www.youtube.com/feeds/videos.xml?' + q))
    eps = []
    for e in root.findall('a:entry', NS):
        link = e.find('a:link', NS)
        if link is not None and '/shorts/' in link.get('href', ''):
            continue
        eps.append({'id': e.find('yt:videoId', NS).text, 'title': e.find('a:title', NS).text, 'published': e.find('a:published', NS).text})
    eps.sort(key=lambda x: x['published'], reverse=True)
    return eps[0] if eps else None


def first_video(data):
    found = []

    def walk(o):
        if found:
            return
        if isinstance(o, dict):
            lv = o.get('lockupViewModel')
            if isinstance(lv, dict) and len(str(lv.get('contentId', ''))) == 11:
                md = (lv.get('metadata') or {}).get('lockupMetadataViewModel') or {}
                found.append({'id': lv['contentId'], 'title': (md.get('title') or {}).get('content', '')})
                return
            vr = o.get('playlistVideoRenderer') or o.get('videoRenderer')
            if isinstance(vr, dict) and vr.get('videoId'):
                found.append({'id': vr['videoId'], 'title': ''.join(r.get('text', '') for r in (vr.get('title') or {}).get('runs', []))})
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data)
    return found[0] if found else None


def from_page(q):
    kind, val = q.split('=', 1)
    url = ('https://www.youtube.com/channel/%s/videos' % val) if kind == 'channel_id' else ('https://www.youtube.com/playlist?list=%s' % val)
    html = get(url).decode('utf-8', 'replace')
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', html, re.S)
    if not m:
        raise ValueError('no page data')
    return first_video(json.loads(m.group(1)))


prev = {}
try:
    prev = json.loads(get('https://gridironinnovations.com/latest.json?ts=%d' % time.time()))
except Exception as ex:
    print('no previous latest.json:', ex)
if not isinstance(prev, dict):
    prev = {}

out = {}
for key, q in FEEDS.items():
    for name, fn in (('feed', from_feed), ('page', from_page)):
        for attempt in range(2):
            try:
                v = fn(q)
                if v and v.get('id'):
                    out[key] = v
                    print(key, 'from', name)
                break
            except Exception as ex:
                print(key, name, 'attempt', attempt + 1, 'failed:', ex)
                time.sleep(3)
        if key in out:
            break
    if key not in out:
        out[key] = prev.get(key) or SEED[key]
        print(key, 'kept', 'previous' if prev.get(key) else 'seed')

with open(sys.argv[1], 'w') as f:
    json.dump(out, f)
print(json.dumps(out, indent=1))
