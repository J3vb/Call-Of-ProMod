# Match sound cues

This is a source bank and an offline listening guide. The [runtime audio](../Runtime.md) plays every family in it. The [manifest](../../../ArtSource/Audio/Match/manifest.json) contains 52 short mono one-shots. See the [source notice](../../../ArtSource/Audio/Match/README.md) for authorship and terms.

## Audition

Run from the root with Python 3.11+ and its standard library. The default command synthesizes the previews locally without opening a player. It works with LFS pointers. Use `--write` only to replace the bank and manifest from the score. The seed is the action and take name, so adding a take leaves the others stable.

```powershell
python tools/audio_match/render.py
python -m unittest tools.audio_match.test_match_audio -v
```

In the ignored `CallOfProMod/Saved/AudioPreview/` folder each WAV has a same-name text file listing every onset in seconds. The reels preserve the relative levels and add 5 dB for audition only. All three are mono, measured with FFmpeg's `ebur128=peak=true` filter at −5.0 dBTP. Keep the original gain on import.

| Reel | Length | Integrated | Listening landmarks in seconds |
| --- | ---: | ---: | --- |
| `Match_Round.wav` | 19.31 s | −27.6 LUFS | 0.20 start, 1.05 drop, 1.71 pickup, 2.80 keys, 3.74 cancel, 4.65 retry keys, 9.05 armed, 10.05 ticking, 11.49 reverse keys, 14.05 double pulse, 17.65 safe, 18.40 end |
| `Match_Combat.wav` | 7.52 s | −23.3 LUFS | 0.20 DM, 1.02 two hits then elimination, 1.71 damage, 2.44 loss, 3.70 TDM, 4.59 respawn, 5.08 damage, 5.50 hits then elimination, 6.40 win |
| `Match_Expiry.wav` | 3.86 s | −23.6 LUFS | 0.20 and 1.20 urgent ticks, 2.20 power collapse, 2.95 end |

These are montages. The first switches from the previous carrier to the new carrier, then to the defender. It preserves the five-second plant and seven-second defuse, cutting the middle of the fuse. The second cuts between lives and modes. No weapon, movement, room acoustics or distance processing is baked in.

## Playback proposal

Keep 48 kHz PCM16 mono on import, no automatic gain, pitch randomization or looping. Use the cue ID prefix `Match.` and the two-digit suffix from the manifest. Choose a different take from the last one per action, except for the fixed pad mapping. The mix owner controls final levels and attenuation.

| Family and action | Takes | Recipient and trigger |
| --- | ---: | --- |
| `Round.Start`, `Round.End` | 2 each | Neutral 2D for a new S&D live round and a settled round. Use just one ending per round. |
| `Case.Drop`, `Case.Pickup` | 3 each | Previous carrier on a confirmed drop or new carrier on pickup, private 2D. Ignore initial assignment, disconnect cleanup, plant consumption, resets and corrections. |
| `Case.Key`, `Case.Cancel` | 7, 2 | Operator only during a hold. Cancel once on interruption, suppress on completion. Never publish hold state through audio. |
| `Case.Armed`, `Case.Defused`, `Case.Expired` | 2 each | Public 2D on confirmed Planted, Defused or Detonation respectively. No operator, site or direction in the cue. Expired is a short result sound. Leave any physical blast to the world mix. |
| `Case.Tick`, `Case.Urgent` | 3 each | The only spatial cues. After public confirmation, emit once from the fixed planted case. Never attach to a carrier or defender. |
| `Deathmatch.Start`, `TeamDeathmatch.Start` | 2 each | 2D on entry into Live. Use Deathmatch for individual play and duel. No objective cues in respawn modes. |
| `Respawn.Ready` | 2 | Local owner only on confirmed re-entry into play after death in a respawn mode. |
| `Combat.Hit`, `Combat.Elimination` | 4, 3 | Shooter only on confirmed enemy damage. One per shot. A confirmed credited elimination follows the hit. No extra cue per pellet, target part or score change. |
| `Combat.Damage` | 4 | Injured owner only on a confirmed health decrease in the same life. No direction, attacker identity, damage tier, healing or respawn cue here. |
| `Result.Win`, `Result.Loss` | 2 each | Local 2D outcome on MatchOver, replacing Round.End. Compare stable team to Winner, or participant to WinnerId in free-for-all. Use a neutral end for observers. A tied clock alone settles nothing. |

### Timing and privacy

The design follows the game-mode and KITE 07 work in progress. The [portable match rules](../../match/README.md) may use different deadlines. Read live authority values at integration time. The demo supplies timing only for audition.

- Align key onsets to the seven nominal KITE contacts at normalized progress `0.12 + i * 0.82 / 6`, for `i = 0..6`. Use pads `06 01 05 03 07 02 04` for plant and reverse for defuse. The first contact may move with the lid and wrist. Trigger once on arrival, including on the held first and last pads. Gate by the local hold token and stop scheduling immediately on release.
- Schedule from the synchronized public deadline only while Planted. Try one tick every five seconds above ten remaining, one per second at ten through six, then one double pulse at five through one. Skip missed boundaries. Stop on phase exit, reset or travel. Never infer a result at zero. Try full level inside 1 m and a smooth falloff to silence by 9 m with occlusion. Suppress the sound if the public location is unavailable.
- Deduplicate on session, round, event or hold token, and beat. Use one listener path for host and remote presentation. Multiple property notifications for one snapshot must converge before firing. Initialize silently on join or resync. Keep private confirmations away from spectators, other clients and dedicated servers. Do not replay old events on possession changes.
- Keep other players' footsteps at full level. Limit key, damage and hit playback to one voice per action per listener with short release on replacement. Space accepted damage cues at least 85 ms apart. Reserve about 0.75 s after a case result before the ending marker. Drop queued markers when the phase advances.
- In the proposed gameplay bridge, owner-only carrier and hold fields can drive private presentation. A flag change on its own cannot prove the reason a hold or carry ended. If ambiguous, suppress the cue. The current proposed `ClientHit` also covers lethal shots. The elimination cue follows the listener's own kill count, which the roster already shows to that player. Never derive new intel from a multicast, an animation, another player's scoreboard delta or a client trace.

## Checks and limits

The 52 dry files total 17.758 s. Sample and FFmpeg true peaks span −18 to −10 dB, with durations of 68–940 ms. At a threshold of 32 PCM counts (about −60 dBFS), leading quiet spans 0.08–1.38 ms and trailing quiet 9.56–27.82 ms. Every first and last sample is zero. No loops or loop transitions exist. Maximum absolute zero-lag normalized correlation within one action is 0.830 rounded up. This catches nearly identical samples and cannot establish perceived variety. The four-voice unity-gain overlap fixture peaks at −7.25 dBFS.

The tests synthesize the bank and check expected byte counts even on pointer-only CI. A hydrated checkout also compares each PCM payload against the score within one sample count. Use `python tools/check.py --hydrated` to verify LFS lengths and hashes against the index.

Still required after runtime integration: listen in PIE on headphones and speakers, compare with gunfire and footsteps, and check a listen host and two clients under latency and packet loss. Exercise interrupted holds, losing the carrier, picking up, late join, phase transitions, spectator switches, lethal hits, blocked friendly fire, respawn and a tied clock. Check that recipients hear each allowed event once and receive no private cues from another player. Offline measurements do not verify acoustic masking or network delivery.
