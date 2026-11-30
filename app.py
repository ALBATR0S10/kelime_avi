import os
import re
import requests
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import lyricsgenius

app = Flask(__name__, static_folder='.')
CORS(app)

GENIUS_TOKEN = os.environ.get("GENIUS_TOKEN", "")
genius = lyricsgenius.Genius(GENIUS_TOKEN)
genius.verbose = False

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/ara')
def ara():
    q = request.args.get('q', '')
    if not q:
        return jsonify([])
    try:
        res = genius.search_songs(q, per_page=6)
        sonuclar = []
        for hit in res['hits']:
            s = hit['result']
            sonuclar.append({
                'id': s['id'],
                'title': s['title'],
                'artist': s['primary_artist']['name']
            })
        return jsonify(sonuclar)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/sozler')
def sozler():
    song_id = request.args.get('id')
    if not song_id:
        return jsonify({'lyrics': ''})
    try:
        # 1. Genius API'den şarkı adı ve sanatçıyı al (API engellenmez)
        song_info = genius.song(int(song_id))['song']
        title = song_info['title']
        artist = song_info['primary_artist']['name']
        
        # Parantez içindeki (feat. ...) kısımlarını temizle ki daha net eşleşsin
        clean_title = re.sub(r'\(.*?\)', '', title).strip()

        # 2. Bulut sunucuları engellemeyen LRCLIB API'den sözleri çek
        r = requests.get(
            "https://lrclib.net/api/get",
            params={"artist_name": artist, "track_name": clean_title},
            timeout=10
        )
        if r.status_code == 200 and r.json().get("plainLyrics"):
            return jsonify({'lyrics': r.json()["plainLyrics"]})

        # Tam eşleşme çıkmazsa LRCLIB arama ucunu dene
        r2 = requests.get(
            "https://lrclib.net/api/search",
            params={"q": f"{artist} {clean_title}"},
            timeout=10
        )
        if r2.status_code == 200:
            for item in r2.json():
                if item.get("plainLyrics"):
                    return jsonify({'lyrics': item["plainLyrics"]})

        return jsonify({'lyrics': ''})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
