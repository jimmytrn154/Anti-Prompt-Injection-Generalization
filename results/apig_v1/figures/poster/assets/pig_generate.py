import base64, sys, concurrent.futures as cf, openai
c = openai.OpenAI()
STYLE = ("Flat vector illustration for an academic conference poster, clean bold shapes, thick rounded outlines, "
         "limited palette: soft pink pig, teal (#45C4C4), white, small red accents; no text, no letters, no words, no numbers; "
         "isolated subject on a perfectly flat solid pure green (#00FF00) chroma-key background with no shadows, no gradient and no green anywhere on the subject, centered, whole body visible, friendly mascot style.")
P = {
 "guard": "A cute pink pig security guard mascot wearing a teal guard cap, holding a round teal shield with a white check mark, "
          "standing in front of a small gate. One incoming speech bubble wearing a cheap disguise (fake glasses and moustache) "
          "is stopped by the shield with a small red X; a plain white speech bubble passes through freely. ",
 "detective": "A cute pink pig detective mascot with a teal cap, peering through a large magnifying glass at a speech bubble "
          "that is wearing a disguise mask (fake glasses and moustache), revealing a small red warning triangle inside the bubble. "
          "Two or three plain white speech bubbles float calmly nearby. ",
 "shield": "A cute pink pig knight mascot holding a big teal shield, deflecting several small red jagged arrow-shaped speech bubbles "
          "that come from different directions and in different shapes, while a few plain white speech bubbles float safely behind the pig. ",
}
out = sys.argv[1]
def run(k):
    r = c.images.generate(model="gpt-image-2", prompt=P[k] + STYLE, size="1024x1024",
                          quality="high", n=1)
    open(f"{out}/{k}.png", "wb").write(base64.b64decode(r.data[0].b64_json)); return k
with cf.ThreadPoolExecutor(3) as ex:
    for f in cf.as_completed([ex.submit(run, k) for k in P]):
        try: print("ok", f.result())
        except Exception as e: print("ERR", repr(e)[:300])
