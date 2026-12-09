import json, sys, time, urllib.request
import xml.etree.ElementTree as ET

FEEDS = {
    'if': 'channel_id=UCSK7Wg-KdLMJKnKltVT7Agg',
    'og': 'channel_id=UC8zkG_RahgwuSPBHLIBGnAA',
    'golf': 'channel_id=UCjx2WMa005Avcttt9Uam-3Q',
    'tws': 'playlist_id=PLVOYVYvVD9YI',
    'sfh': 'playlist_id=PLihC6TAafKWcDbvIlAMc87HibcOlDYf8c',
    'ipwt': 'playlist_id=PLbMWADTq4QL4',
}
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
UA = {'User-Agent': 'Mozilla/5.0'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read()


# last good copy from the live site, used for any feed that fails this run
prev = {}
try:
    prev = json.loads(get('https://gridironinnovations.com/latest.json?ts=%d' % time.time()))
except Exception as ex:
    print('no previous latest.json:', ex)

out = {}
for key, q in FEEDS.items():
    for attempt in range(3):
        try:
            root = ET.fromstring(get('https://www.youtube.com/feeds/videos.xml?' + q))
            eps = []
            for e in root.findall('a:entry', NS):
                link = e.find('a:link', NS)
                if link is not None and '/shorts/' in link.get('href', ''):
                    continue
                eps.append({'id': e.find('yt:videoId', NS).text, 'title': e.find('a:title', NS).text, 'published': e.find('a:published', NS).text})
            if eps:
                eps.sort(key=lambda x: x['published'], reverse=True)
                out[key] = eps[0]
            break
        except Exception as ex:
            print(key, 'attempt', attempt + 1, 'failed:', ex)
            time.sleep(4)
    if key not in out and isinstance(prev, dict) and prev.get(key):
        out[key] = prev[key]
        print(key, 'kept previous')

with open(sys.argv[1], 'w') as f:
    json.dump(out, f)
print(json.dumps(out, indent=1))
