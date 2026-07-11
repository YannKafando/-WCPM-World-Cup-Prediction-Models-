#### This file is for scrapping data all over the web 

from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs

url = input("Entre le lien YouTube : ")

video_id = parse_qs(urlparse(url).query)["v"][0]

try:
    transcript = YouTubeTranscriptApi().fetch(video_id)

    for ligne in transcript:
        print(ligne.text)

except Exception as e:
    print("Erreur :", e)