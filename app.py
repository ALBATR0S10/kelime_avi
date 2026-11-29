import os
import re
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import lyricsgenius

app = Flask(__name__, static_folder='.')
CORS(app)

# Render'da Environment Variable olarak ekleyeceğiz (İstersen tırnak içine kendi token'ını da yazabilirsin)
GENIUS_TOKEN = os.environ.get("GENIUS_TOKEN", "BURAYA_TOKEN_YAZ")

genius = lyricsgenius.Genius(GENIUS_TOKEN)
genius.verbose = False
genius.remove_section_headers = True
genius.skip_non_songs = True

def sozleri_temizle(metin):
    if not metin:
        return ""
    metin = re.sub(r'\d*Embed$', '', metin)
    lines = metin.split('\n')
    if lines and "Contributors" in lines[0]:
        lines = lines[1:]
    return '\n'.join(lines).strip()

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
        lyrics = genius.lyrics(song_id=int(song_id))
        return jsonify({'lyrics': sozleri_temizle(lyrics)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)