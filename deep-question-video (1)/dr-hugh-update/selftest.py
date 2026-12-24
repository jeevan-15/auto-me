"""A built-in sample episode so the renderer can be tested with no API key."""
import script_engine as se


def B(say, shot, pose="explain", big="", icons=(), labels=(), bubble="", mood="confused", number="", sfx="none"):
    return se.Beat(say=say, shot=shot, pose=pose, big=big, icons=list(icons), labels=list(labels),
                   bubble=bubble, mood=mood, number=number, sfx=sfx)


SCENES = [
    ("That Voice", [
        B("You play back a voice message, and a complete stranger starts talking. A squeaky one.", "you", "excited", "WHO IS THAT?!", ["phone", "speaker"], bubble="That is NOT me.", mood="shocked", sfx="boing"),
        B("Bad news, my friend. That stranger is you. That is what everyone else has been hearing.", "twist", "mindblown", "IT'S YOU.", ["mic"]),
        B("Hello! I'm Doctor Hugh, and I also hate my own voice. So this is personal.", "host", "excited", "DR. HUGH, REPORTING!", ["mic", "magnifier"], sfx="ding"),
        B("Your first guess is probably that the phone is broken, or cheap, or secretly rude.", "myth", "thinking", "BAD MICROPHONE?", ["phone"]),
        B("Sorry. A decent microphone is annoyingly honest. So the liar is somewhere else.", "host", "thinking", "THE LIAR IS... YOU?", ["magnifier"], sfx="pop"),
    ]),
    ("Two Roads", [
        B("Sound is just the air wobbling. Your voice box wobbles, the air wobbles, ears notice.", "chain", "explain", "SOUND = WOBBLES", ["mouth", "wave", "ear", "brain"], ["you talk", "air wobbles", "ear catches", "brain decodes"]),
        B("But your own ears get a sneaky second delivery, straight through your skull.", "zoom", "excited", "THE SECRET TUNNEL", ["bone"], ["through bone", "VIP entrance"], sfx="whoosh"),
        B("So when you talk, you hear two versions at once. Outside air, and inside bone.", "versus", "explain", "TWO DELIVERIES", ["wave", "bone"], ["through air", "through bone"]),
        B("Bone is very good at passing along the deeper, rumbly parts of your voice.", "board", "explain", "BONE LOVES BASS", ["bone"], ["low rumble", "warm sound", "only for you"]),
        B("Inside your head, you sound like a movie trailer. In a world, where you order noodles.", "you", "excited", "IN YOUR HEAD", ["music", "star"], bubble="I am magnificent.", mood="cool", sfx="drum"),
    ]),
    ("Try This", [
        B("Try it now. Say your name. Then gently close both ears with your fingers and repeat it.", "you", "excited", "TRY IT NOW", ["hand", "ear"], bubble="Jeevan? Jeevan!", mood="happy"),
        B("Booming, right? You blocked much of the air route, and the bone route got the stage.", "twist", "mindblown", "BOOM!", ["ear", "bone"]),
        B("A recording only catches the air version. No skull, no bonus bass, no movie trailer.", "talk", "explain", "THE RECORDING GETS", ["mic", "wave", "cross"], ["microphone", "air only", "no skull"]),
        B("Your friends have only ever known the air version. And they still like you. Brave people.", "you", "excited", "YOUR FRIENDS", ["heart"], bubble="Sounds normal to us!", mood="happy", sfx="pop"),
    ]),
    ("Why It Hurts", [
        B("Still, different should not have to mean horrible. So why do we cringe so hard?", "host", "thinking", "WHY THE CRINGE?", ["question"]),
        B("Your brain has heard your inside voice for years. It is very attached to that guy.", "zoom", "explain", "BRAIN'S FAVOURITE", ["brain"], ["years of practice", "so familiar"]),
        B("Then a recording shows up wearing your name, and your brain calls security.", "you", "excited", "INTRUDER ALERT", ["speaker", "lightning"], bubble="SECURITY!", mood="angry", sfx="scratch"),
        B("It also sneaks out details you miss while talking: nerves, mumbles, that little nose sound.", "talk", "thinking", "BONUS FEATURES", ["mouth", "nose", "magnifier"], ["mumbles", "nose noises", "surprise!"]),
        B("The good news is that familiarity helps. Hear yourself often, and the stranger becomes a roommate.", "chain", "explain", "THE FIX", ["mic", "ear", "clock", "heart"], ["record", "listen", "repeat", "make peace"]),
    ]),
    ("The Answer", [
        B("So, case closed. Air carries your voice to everyone. Your skull adds a private bass boost.", "list", "explain", "CASE CLOSED", ["wave", "bone", "brain"], ["air for them", "bone for you", "brain protests"], sfx="ding"),
        B("The recording is not wrong. Your head was just a very generous sound studio.", "host", "excited", "NICE STUDIO, SKULL", ["star", "bone"]),
        B("Now tell me in the comments what you sound like. I sound like a nervous kettle.", "you", "excited", "YOUR TURN", ["coffee", "music"], bubble="Comment below!", mood="happy", sfx="boing"),
    ]),
]


def sample_board(rounds: int = 5) -> dict:
    """rounds=5 repeats the episode to reach full length for a duration test."""
    scenes, chapters = [], []
    for r in range(rounds):
        for chapter, beats in SCENES:
            scenes.append(se.Scene(beats=[b.model_copy() for b in beats]))
            chapters.append(chapter if r == 0 else f"{chapter} ({r + 1})")
    outline = se.Outline(
        title="Why Does Your Recorded Voice Sound So Weird?", title_alternatives=["Is that really my voice?"],
        thesis="Your skull flatters you.", hook_line=SCENES[0][1][0].say, running_gag="movie trailer voice",
        thumbnail_text="THAT'S NOT ME!", thumbnail_accent_word="NOT", thumbnail_icon="mic",
        description="Self-test episode of the video pipeline.", tags=["voice", "science"], parts=[])
    return {"scenes": scenes, "outline": outline, "chapters": chapters, "framework": "selftest",
            "hook_style": "selftest", "sources": [], "claims": []}
