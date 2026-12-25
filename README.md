# Lobby bench: gamer lobbies, moles and interviews with known truth

A program invents every case, so it knows the truth. A model only turns the facts into the way people talk, and code checks that no fact was added, lost or changed. No model judges the answers.

| Set | What has to be understood | Cases | Best simple trick |
|---|---|---|---|
| `lobby.py` | plan, jokes, corrections, a false claim, a player who gives orders to the assistant | 20 lobbies, 200 questions | 31% |
| `hard.py` | the same with seven players who take the headset off and miss things: who knows what? | 20 lobbies, 200 questions | 13% |
| `mole.py` | everybody says where he was, one lies, a solver proves that only one can be it | 60 puzzles, 5 to 11 players | 23% |
| `statements.py` | three interviews: where do they contradict each other or themselves? Traps: rounded times, other words, guesses | 20 cases | - |

## Results, 24 December 2026 (small sets, invented and short: read the ranges)
See TABLE files. In short: as TEXT these tasks are solved by today's models. Lobbies 98 to 100 percent, hard lobbies 94 to 98, mole 100. In the interviews nearly every contradiction is found without a false alarm.
So a lobby written down does not measure anything any more. What is left to measure is listening: voices over each other, noise, no names. That needs models that can hear, it is not done.

## Faults of ours, found on the way
- The first scoring counted "Mill first" as wrong for "mill". Repaired: an answer is right when it names the right choice and no other.
- In the interviews the point "what they had to eat" was no real contradiction (one ate, the other did not). It does not count any more.
- The first lobbies could be guessed at 48 percent by taking the last word that was named. Now traps come after the right answer.

## Films
`lobby_film.py NNN` (companion video script) (a lobby with one question at the end) and `lobby_film.py mole NNN` (five statements, one liar, five seconds to think). 20 lobbies and 30 moles are written.
All players and the game Lantern Raid are invented. Nothing is taken from Call of Duty.
