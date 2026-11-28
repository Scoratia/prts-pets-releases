from random import Random
from prts_pets.modules.dialogue.catalogue import Catalogue
from prts_pets.modules.voice.player import VoicePlayer
import hashlib

resources = controller.resources
old_animation = resources.root / 'characters/wisadel/skins/default/animations/idle.rfa'
old_hash = hashlib.sha256(old_animation.read_bytes()).hexdigest()
voice_results = []
for role_id, language in [('wisadel','en'),('chen','zh_dialect')]:
    result = []
    resources.request(role_id, language, lambda ready,error: result.append((ready,error)))
    wait_for(lambda: bool(result), limit=360)
    assert result[0][0], result
    assert resources.ready(role_id, language)
    root = resources.root / 'characters' / role_id
    catalogue = Catalogue(root, language=language)
    assert catalogue.lines and all('/'+language+'/' in str(line.audio).replace('\\','/') for line in catalogue.lines)
    player = VoicePlayer()
    try:
        line = catalogue.choose('click', Random(7))
        assert line is not None and player.play(line)
        wait_for(lambda: player.playing, limit=12)
        settle(150)
        player.stop()
        assert not player.busy
    finally:
        player.close()
    voice_results.append((role_id, language, len(catalogue.lines)))
assert hashlib.sha256(old_animation.read_bytes()).hexdigest() == old_hash
assert 'en' in controller.registry.characters['wisadel'].voice_languages
report.update(real_english_and_dialect_playback=True,incremental_voice_keeps_animation=True)
print('Real native voice acceptance '+json.dumps(voice_results),flush=True)

assert 'en' in controller.registry.characters['ash'].voice_languages
ash_recipe = json.loads((resources.root/'characters/ash/downloads.json').read_text('utf-8'))
assert ash_recipe['voices']['en'] == ash_recipe['voices']['ja']
report.update(ash_english_reuses_legacy_cache=True)
