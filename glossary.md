# Glossary - Houkago Shounen

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` enforces the tables: a line whose Japanese has the JP term must have the EN form.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-kun, -chan, -san, -sensei). Name order: Western (given name first).
- The game adds -kun / -chan / -san or a nickname to `{Name}` by itself, by who speaks (table in docs/style-reference.md).
  Never write an honorific behind `{Name}`.
- Romanisation: official English names where they exist, else Hepburn without macrons. No official names and no earlier patch
  were found for this game.
- Credits: English.
- Keep light JP flavour: rakugo, menko, fugashi, kinako, Jizo, Tanabata stay; the English around them makes them clear.
- Sound effects: *Slam!* only for a noise; a character's own cry is plain text.
- Abbreviations: full names and terms everywhere.
- American spelling (Mom, color, gray). Period: the 1970s, so no modern slang.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ and … -> ..., ！？ -> !?, （thought） -> (thought), ～ -> a stretched word
  ("Sooo", "pleeease") or nothing; never print ~.
- One … or several: `...`. A line that is only two or more … ("……", "………") becomes "......".
- Laughs: へへへ Heh heh heh, えへへ Hehe, うふふ Hee hee (women: Hehe), ガハハ Gahaha, わははは Wahaha, くふふ Kufufu (Makoto only),
  はっはっは Ha ha ha, あははは Ahahaha.
- Voices: docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 井上先生 | Inoue-sensei | | typed-in form; {Sensei} prints "Kiyomi-sensei" | Miss Inoue, Ms. Inoue |
| きよみ先生 | Kiyomi-sensei | | Kiyomi Inoue, homeroom teacher, "24" | Miss Kiyomi |
| 戸田先生 | Toda-sensei | | kindergarten teacher, Hideki's old crush | Miss Toda |
| 委員長 | Class Rep | | Chikako's title, used as her name | Class President, Prez |
| 委員長さん | Class Rep | | Sensei to Chikako; no -san | |
| カミナリおやじ | Old Man Thunder | | shouting neighbor next to the vacant lot | |
| カワブチ隊長 | Captain Kawabuchi | | TV explorer | |
| ロバ助師匠 | Master Robasuke | | rakugo master Robasuke Umazuratei | |
| ロバ助 | Robasuke | | | |
| ユキちゃん | Yuki-chan | | Takeshi's little sister Yukiko | |
| ゆきこ | Yukiko | | | |
| 保 | Tamotsu | | Yoshio's little brother | |
| よっちゃん | Yocchan | | Yoshio | |
| のりちゃん | Nori-chan | | Noriko | |
| お地蔵さん | Jizo | | stone statue on the summit and at the foot of the hill: "the Jizo statue" | |
| 口さけ女 | Slit-Mouthed Woman | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 昭和町商店 | Showa-cho Store | | the painted shop sign, 40 px wide, says "SHOWA STORE" (`gfx/scenes.py`) | |
| 昭和町 | Showa-cho / Town | | "town" only in the three album titles that have no room | Showa Town |
| あられ屋 | Arareya | | sweet shop; its owner is Granny, "the Arareya granny" | Araya |
| 千願神社 | Sengan Shrine | | | |
| 千願様 | Lord Sengan | | | |
| 千願階段 | Sengan Steps | | | |
| 元町通り | Motomachi Street | | | |
| １丁目通り / 一丁目通り / 一丁目通 | 1-Chome Street | | | |
| ひみつ基地 | secret base | | capital letters only as a place name on the top screen | |
| 空き地 | vacant lot | | | empty lot |
| 裏山 | back hill | | "the back hill" | back hills, back mountain |
| 廃トンネル | abandoned tunnel | | | |
| 校舎裏 | behind the school | | | |
| 下駄箱 | shoe locker | | | |
| ニュータウン | New Town | | | |
| 団地 | apartment complex | | | |
| 昭和駅 | Showa Station / Station Platform | | "Station Platform" is the place name only | |
| 草の湯 | Kusanoyu | | the bathhouse | |
| 銭湯 | bathhouse | | | public bath |
| 土手 | embankment | | | |
| 河原 | riverbank | | | |
| 河川敷 | riverside | | | |
| あぜ道 | paddy path | | | |
| 貸本屋 | rental bookshop | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| おてんと参り | Sun Pilgrimage | | pray at the shrine, climb, pat the Jizo in the sunlight, 100 times | |
| 七不思議 | Seven Mysteries | | | Seven Wonders |
| ナゾのクラスメート | Mystery Classmate | | | |
| 秘境探検隊 | Lost World Expedition | | Thursday TV show | |
| 少年探検隊 | Boys' Expedition | | | |
| 歌番組 | song show | | | |
| シュガーレス | Sugarless | | girl idol trio | |
| 恋するスパイ | Spy in Love | | their single | |
| ブロマイド | star photo | | | bromide |
| スーパーカー消しゴム | supercar eraser | | | |
| スー消し | car eraser / Eraser Race / Eraser Sumo | | | |
| スー消しすもう | Eraser Sumo | | | |
| スー消しレース | Eraser Race | | | |
| マシン | machine | | the car eraser you play with | |
| めんこ | menko | | | |
| 牛乳キャップ | milk cap | | | |
| 王冠 | bottle crown | | metal, never "cap" | |
| 空きビン | empty bottle | | | |
| ガチャだま | capsule toy | | | gacha |
| スクラッチくじ | scratch card | | | |
| ピカデリーサーカス | Piccadilly Circus | | | |
| 宇宙旅行ゲーム | Space Trip | | | |
| 超マシンダン合金 | Machindan Alloy | | die-cast robot | |
| 金のエンゼル | Gold Angel | | | |
| 銀のエンゼル | Silver Angel | | | |
| エンゼルマーク | Angel Mark | | | |
| おもちゃのカンヅメ | Toy Can | | | |
| チョコボール | Choco Ball | | | |
| 酢イカ | pickled squid | | | vinegared squid |
| ふ菓子 | fugashi | | | |
| あんずアメ | apricot candy | | | |
| きなこアメ | kinako candy | | | |
| ヒモつきアメ | string candy | | | |
| 串カステラ | castella stick | | | |
| ソースあられ | sauce arare | | | |
| まきラムネ | Ramune Roll | | | |
| 粉末ジュース | juice powder | | | |
| 炭酸ジュース | soda | | | |
| レーズンパン | raisin bread | | | |
| コロッケ | croquette | | | |
| 割引券 | discount coupon | | | |
| マスコット人形 | mascot doll | | Yukiko's charm, in the wrong shoe locker | |
| ビーズの指輪 | bead ring | | | |
| 帰りの会 | class meeting | | end of the school day | |
| お別れ会 | farewell party | | | |
| よせがき | message board | | signed by the whole class | |
| 将来の夢 | dream for the future | | essay "My Dream for the Future" | |
| 落語 | rakugo | | | |
| 寿限無 | Jugemu | | | |
| スチュワーデス | stewardess | | Kaoru's dream | flight attendant |
| オトコオンナ | tomboy | | taunt for Kaoru | |
| さかあがり | back hip circle | | on the horizontal bar | |
| 手すりすべり | banister slide | | | |
| ケンケンパ | hopscotch | | | |
| ホッピング | pogo stick | | | |
| フラフープ | hula hoop | | | |
| ゴム飛び | elastic jump | | | |
| 広島カープ | Hiroshima Carp | | | |
| ブリキのロボット | tin robot | | Dad's, left in the tunnel | |
| 超人ライダー | Super Rider | | TV hero | |
| ぽろぽろエックス | Poroporo X | | TV show | |
| ようかいけむり | Monster Smoke | | | |
| 私立探偵ケビン | Private Eye Kevin | | novel series | |
| 沈黙のひみつ | The Secret of Silence | | its newest book | |

## Fixed lines
| JP | EN |
|---|---|
| ラジャー | Roger |

- おあとがよろしいようで (Yoshio's rakugo exit): "And on that note, folks!"
- ちかれたび～: "I'm plumb tuckered!"
- また会う日まで (Makoto's exit): "Until we meet again."
- 事実は小説より奇なり (Makoto's motto): "Truth is stranger than fiction."
- ファイトー！ / いっぱーつ！: "Fiiight..." / "...ON!"
- ひみつ基地に行こうぜ！ (first scene and ending): "Let's go to the secret base!"
- 起立 / 礼 / 着席: "Stand!" / "Bow!" / "Sit!"
- あいかわらずヒマそう (Hideki, Makoto): "nothing better to do, as usual"
- しけたツラ (Takeshi): "sorry mug"
- Step game (rock-paper-scissors on the stairs): グー グリンピース R-A-I-S-I-N, チョキ チョコレート S-U-N-D-A-E, パー パイナップル P-E-A-N-U-T.
- じゃん・けん・ぽん: "Rock, paper, scissors!"; あいこでしょ: "And again!"
- カズ彦王子 / かずゆき彦王子: "Prince {=Kazu} the Great"
- Class goldfish: サンダー Thunder, キャンディー Candy, 金さん Goldie. Kitten, if Noriko names it: プリン Pudding.

## Decisions from earlier batches
Use these forms (the check does not enforce them):
- School: 校庭 schoolyard; 廊下 hallway; 職員室 teachers' room; 用務員さん janitor; 下駄箱 shoe locker, うわばき indoor shoes; プリント handout; 転校 change schools; 掃除当番 cleaning duty; 給食係 lunch duty; 給食 school lunch; 献立表 lunch menu; 移動教室 overnight class trip; 修学旅行 school trip; 秋祭り autumn festival; 鉄棒 the bars; 飼育係 animal monitor; 卒業証書 graduation certificate; 落し物ボックス lost-and-found box; 八宝菜 chop suey; 豚汁 pork miso soup; くじらの竜田揚げ deep-fried whale; 前ならえ "Arms out!".
- Things: ラジカセ cassette player; ポスト mailbox; 絵馬 wooden plaque; 駄菓子 penny candy; 景品 prize; はり紙 notice; ちえの輪 wire puzzle; ニオイ消しゴム scented eraser; 記念切手 commemorative stamp (item list, 98 px: "Commem. Stamp"); ベーゴマ beigoma top; 銀玉鉄砲 pellet gun; タッチペン stylus; ランドセル school bag; ジャージ gym clothes; 特撮 live-action.
- Places in talk: 通学路 school road; 山頂 summit; 山道 hill path; 昭和駅前 outside Showa Station.
- People: カミナリ alone "Thunder"; マドンナ belle of the class; ガリベン bookworm, ガリベンメガネ four-eyed bookworm; チビメガネ four-eyed shrimp; メガネザル four-eyed monkey; 女番長 boss of the girl gang; 正義の悪ガキ rascals for justice; 馬面亭ロバ助 Robasuke Umazuratei.
- Setsuko's バッカじゃないの？ "What are ya, some kinda dummy?"
- 文通 being pen pals, 文通相手 pen pal; 単身赴任 unaccompanied posting; 合宿 sleepover; 水切り skipping stones; 階段のぼり the step game; ウルトラＣ Ultra C; へそくり secret stash; せんべつ parting token.
- いただきます "Let's eat!" (Dad: "Let's dig in!"); めしあがれ "Eat up, everyone."; ごちそうさまでした "Thank you for dinner."; おそまつさまでした "You're very welcome."
- おそまつでやんした (Yoshio) "A sorry show that was, good neighbors!"; まんじゅう怖い "Scared of Manju".
- The typed dream {=Dream} is free text, so no article: "My dream is to be... {=Dream}." Counts read right for 1 too: "Times: {=N}", "I'm at {=N}".
- The postbox rumor: "Mail a letter in this mailbox on Tanabata, and you can meet whoever you want to see."
- {X}と前よりなかよくなった気がする "I feel like {X} and I are better friends than before."
- A centered heading (leading spaces in the Japanese): keep leading spaces so it stays centered; no dashes.

## Words drawn as graphics
Not checked by a tool; text that names a button or page uses the same words (`gfx/*.py`).
- Menu: 持ちもの Items; コレクション Collection; アルバム Album; 友だちメモ Friend Notes; 対戦メモ Match Notes; 時間設定 Time Speed; ものがたり Story; データ消去 Erase Data; カード Cards.
- Pages: あられ屋コレクション Arareya Collection; 牛乳キャップコレクション Milk Cap Collection; スーパーカー消しゴム Supercar Erasers (icon: Car Erasers); レース Race; すもう Sumo.
- Keys: 選択 Select; 決定 OK; 戻る Back; 入力・決定 Enter; 閉じる Close; ヘルプ Help; 説明 Info; 拡大 / 縮小 Zoom in / out; 買う Buy; やめる Quit; 交換する Trade.
- Stats and matches: おもさ Weight; すべり Slide; あたり Hit; 勝ち / 負け / 分け Win / Loss / Draw; 操作説明 Controls; あそびの説明 How to Play.
