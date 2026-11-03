# generation_qwen2.5-7b_strict_ru

| Метрика | Значение |
|---|---|
| fact_cov | 0.047 |
| false_refusal | 0.581 |
| refusal_ok | 1.000 |
| cite_precision | 0.500 |
| cited | 1.000 |
| ctx_hit@5 | 0.326 |
| ctx_recall@5 | 0.302 |
| faithfulness | 4.472 |
| correctness | 4.321 |
| latency_s | 59.421 |

## По типам вопросов

| Тип | n | FactCov | Отказы | Correctness |
|---|---|---|---|---|
| factoid | 13 | 0.08 | 6/13 | 4.38 |
| lookup | 12 | 0.00 | 8/12 | 4.42 |
| procedural | 9 | 0.06 | 6/9 | 4.11 |
| context | 9 | 0.06 | 5/9 | 3.56 |
| unanswerable | 10 | nan | 10/10 | 5.00 |

## Ответы

**q01 (factoid) По какому адресу Холмс и Ватсон сняли квартиру?**  
Эталон: At 221B Baker Street (A Study in Scarlet, ch. II).  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказаться, так как в提供的信息中没有提到地址。  

**q02 (factoid) Кто для Шерлока Холмса всегда «та женщина»?**  
Эталон: Irene Adler (A Scandal in Bohemia).  
Ответ: Для Шерлока Холмса всегда «та женщина» — Ирена Адлер. [1] "The Adventures of Sherlock Holmes"  
Судья: faithfulness=5.0, correctness=5.0 — 完全符合  

**q03 (factoid) Как зовут квартирную хозяйку Шерлока Холмса?**  
Эталон: Mrs. Hudson.  
Ответ: Миссис Хадсон. [1] "Миссис Хадсон, хозяйка квартиры Шерлока Холмса, была долготерпеливой женщиной." — The Adventures of Sherlock Holmes › The Adventure of the Dying Detective  
Судья: faithfulness=3.0, correctness=1.0 — Answer is partially correct but not fully supported by the passages. The reference answer is Mrs. Hudson, not Missis Хадсон. The passage mentions Mrs. Hudson as the landlady, but the answer uses a dif  

**q04 (factoid) На сколько лет Майкрофт старше Шерлока?**  
Эталон: Seven years (The Greek Interpreter).  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказа, так как в текстах не содержится ответа на вопрос.  

**q05 (factoid) В каком клубе бывает Майкрофт Холмс?**  
Эталон: The Diogenes Club.  
Ответ: Майкрофт Холмс бывает в Diogenes Club. [1]  
Судья: faithfulness=5.0, correctness=5.0 — 完全符合  

**q06 (factoid) Кого Холмс называет «Наполеоном преступного мира»?**  
Эталон: Professor Moriarty (The Final Problem).  
Ответ: Холмс называет Рождественского «Наполеоном преступного мира». [1] "The Final Problem"  
Судья: faithfulness=1.0, correctness=1.0 — Made-up answer  

**q07 (factoid) У какого водопада произошла последняя схватка Холмса и Мориарти?**  
Эталон: The Reichenbach Falls in Switzerland.  
Ответ: В последней схватке Холмса и Мориарти произошла близ водопада Рейхенбах. [1] The Memoirs of Sherlock Holmes › The Final Problem  
Судья: faithfulness=5.0, correctness=5.0 — 完全符合  

**q08 (factoid) Какое слово было написано кровью на стене в «Этюде в багровых тонах»?**  
Эталон: RACHE (German for 'revenge').  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказаться, так как в текстах нет ответа на вопрос.  

**q09 (factoid) Что убило Джулию Стоунер в «Пёстрой ленте»?**  
Эталон: A swamp adder, the deadliest snake in India, sent through the ventilator by Dr. Grimesby Roylott.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат информации о том, что убило Джулию Стоунер.  

**q10 (factoid) Где был найден голубой карбункул?**  
Эталон: In the crop of a Christmas goose.  
Ответ: Был найден голубой карбункул в боку гуся [2] "The Adventure of the Blue Carbuncle".  
Судья: faithfulness=5.0, correctness=5.0 — 准确且完全符合  

**q11 (factoid) С какого предка началось проклятие Баскервилей?**  
Эталон: Hugo Baskerville.  
Ответ: Согласно рассказу Хьюго Баскервилля его сыновьям Роджеру и Джону, проклятие началось с Хьюго Баскервилля, жившего в 1647 году [1][2].  
Судья: faithfulness=5.0, correctness=5.0 — 准确且完全基于提供的段落  

**q12 (factoid) На каком инструменте играет Шерлок Холмс?**  
Эталон: The violin.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказа, так как в текстах не упоминается, на каком инструменте играет Шерлок Холмс.  

**q13 (factoid) Где Холмс хранит табак?**  
Эталон: In the toe end of a Persian slipper (The Musgrave Ritual).  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказа, так как в текстах не содержится ответа на вопрос.  

**q14 (lookup) Что было спрятано в одном из шести бюстов Наполеона?**  
Эталон: The famous black pearl of the Borgias.  
Ответ: В одном из шести бюстов Наполеона спряталась черная жемчужина Боргия [2].  
Судья: faithfulness=5.0, correctness=5.0 — 完全符合  

**q15 (lookup) Какую работу Лига рыжих дала Джабезу Уилсону?**  
Эталон: To copy out the Encyclopædia Britannica in an office, so he would be away from his shop.  
Ответ: Лига рыжих дала Джабезу Уилсону работу копирования статьей А в Энциклопедии Британики. [1] "The Red-Headed League"  
Судья: faithfulness=5.0, correctness=5.0 — 完全符合  

**q16 (lookup) Что на самом деле нужно было преступникам в «Союзе рыжих»?**  
Эталон: They were tunnelling from Wilson's pawnshop into the vault of the City and Suburban Bank to steal French gold.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат ответа на поставленный вопрос.  

**q17 (lookup) Кто посылал Элси Кьюбит послания шифром пляшущих человечков?**  
Эталон: Abe Slaney, a Chicago gangster and her former fiancé.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказа, так как в текстах нет информации о том, кто отправлял Элси Кьюбит сообщения шифром пляшущих человечков.  

**q18 (lookup) Какое сокровище нашли, расшифровав обряд дома Месгрейвов?**  
Эталон: The ancient crown of the kings of England (of Charles I).  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказа, так как в текстах нет ответа на вопрос.  

**q19 (lookup) В чём заключался «странный случай с собакой ночью» в «Серебряном»?**  
Эталон: The dog did nothing in the night-time — it did not bark, so the intruder was someone it knew.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат информации о случае с собакой ночью в Серебряном.  

**q20 (lookup) Кто и чем отрубил большой палец Виктору Хезерли?**  
Эталон: Colonel Lysander Stark, with a heavy blade like a cleaver, as Hatherley hung from a window.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как в提供的段落中没有找到答案。  

**q21 (lookup) Как по-латыни называется яд в «Дьяволовой ноге»?**  
Эталон: Radix pedis diaboli — the devil's-foot root from West Africa.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Правильный отказ  

**q22 (lookup) Что убило Фицроя Макферсона в «Львиной гриве»?**  
Эталон: A jellyfish, Cyanea capillata (the lion's mane).  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат ответа на вопрос.  

**q23 (lookup) Почему собака Баскервилей светилась в темноте?**  
Эталон: Its muzzle was smeared with a cunning preparation of phosphorus.  
Ответ: [1] Светилась собака Баскервилей благодаря смеси, которой она была вымазана. [5] В этом контексте прямо не говорится о собаке, но смесь, о которой идет речь, вероятно, та же, что и на собаке. В контексте отсутствует прямое упоминание о собаке, поэтому точный ответ не может быть дан на основании этих фрагментов.  
Судья: faithfulness=3.0, correctness=2.0 — Somewhat supported, but not directly stated. The answer is partially correct but not fully supported by the passages.  

**q24 (lookup) Кем на самом деле был Стэплтон?**  
Эталон: A Baskerville — the son of Rodger Baskerville, Sir Charles's younger brother.  
Ответ: Стэплтон на самом деле был Фрэнклендом, как следует из диалога между Смитсоном и Уотсоном в главе 10 [5].  
Судья: faithfulness=1.0, correctness=1.0 — Incorrect, passages do not support this answer.  

**q25 (lookup) Под каким именем Холмс работал против немецкого агента фон Борка?**  
Эталон: As Altamont, an Irish-American.  
Ответ: Похоже, в найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат ответа на вопрос.  

**q26 (procedural) Как Холмс понял, что Ватсон был в Афганистане?**  
Эталон: Medical type with a military air → army doctor; dark face but fair wrists → back from the tropics; haggard → hardship and sickness; stiff left arm → wounded; so: Afghanistan.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу  

**q27 (procedural) Как Холмс узнал, где Ирен Адлер спрятала фотографию?**  
Эталон: He staged a false fire alarm with a smoke-rocket; she rushed to the photograph in a recess behind a sliding panel.  
Ответ: [1] [4] Холмс нашел фотографию, когда проверял комнату, разбрасывая мебель и открывая шкафы. [4]  
Судья: faithfulness=2.0, correctness=1.0 — 部分正确但不完全符合原文  

**q28 (procedural) С чего Холмс начал расшифровку пляшущих человечков?**  
Эталон: By frequency: the commonest figure must be E, the most common letter in English.  
Ответ: Холмс начал расшифровку пляшущих человечков, рассматривая различные записи о их действиях. [1] "The Adventure of the Dancing Men"  
Судья: faithfulness=2.0, correctness=1.0 — The answer is partially supported by the passage, but the specific method of frequency analysis is not mentioned. The reference answer is not provided.  

**q29 (procedural) Как Холмс выжил в схватке с Мориарти у водопада?**  
Эталон: He used baritsu (Japanese wrestling) to slip Moriarty's grip; Moriarty fell, Holmes climbed the cliff and hid.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат ответа на вопрос.  

**q30 (procedural) Как Холмс сделал свою болезнь убедительной в «Шерлоке Холмсе при смерти»?**  
Эталон: He fasted for three days (neither food nor drink) and used make-up, to fool Culverton Smith.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как отрицательный ответ на основе отсутствия информации в текстах является правильным.  

**q31 (procedural) Как доктор Ройлотт запускал змею в комнату падчерицы?**  
Эталон: Through a ventilator into the next room; the snake climbed down a dummy bell-rope to the bed.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат информации о том, как доктор Ройлотт запускал змею.  

**q32 (procedural) Как Холмс вышел на вора голубого карбункула?**  
Эталон: He followed the goose: Henry Baker → the Alpha Inn → the dealer Breckinridge in Covent Garden → Mrs. Oakshott → James Ryder, the hotel attendant.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат ответа на вопрос.  

**q33 (procedural) Как Холмс выманил Джонаса Олдейкра из укрытия?**  
Эталон: He set straw smoking in the corridor and had everyone shout 'Fire!', so Oldacre rushed out of his hidden room.  
Ответ: Холмс выманил Джонаса Олдейкра из укрытия, когда тот выскочил из секретного помещения, открывшегося в стене коридора. [1] "The Return of Sherlock Holmes › The Adventure of the Norwood Builder"  
Судья: faithfulness=5.0, correctness=5.0 — 准确且完全基于提供的段落  

**q34 (procedural) Как Невилл Сент-Клер зарабатывал деньги в «Человеке с рассечённой губой»?**  
Эталон: By begging in the City disguised as the crippled beggar Hugh Boone.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат информации о том, как Невилл Сент-Клер зарабатывал деньги.  

**q35 (context) Где познакомились Холмс и Ватсон?**  
Эталон: In the chemical laboratory at the hospital (Bart's), introduced by young Stamford.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат информации о том, где познакомились Холмс и Ватсон.  

**q36 (context) Какой принцип Холмс формулирует про исключение невозможного?**  
Эталон: When you have eliminated the impossible, whatever remains, however improbable, must be the truth.  
Ответ: Холмс формулирует принцип исключения невозможного в рассказе "Книга案件中的段落[1]支持了这个问题的答案。[1]《福尔摩斯探案集·血字的研究》  
Судья: faithfulness=3.0, correctness=1.0 — 不完整且有误。虽然段落[1]提到了排除不可能的原则，但系统答案没有完整引用霍姆斯的话，且最后部分是错误的，应为《福尔摩斯探案集·血字的研究》而非案件中的段落。  

**q37 (context) Что Холмс думает о Грегсоне и Лестрейде?**  
Эталон: They are the pick of a bad lot — the best of Scotland Yard, quick and energetic but conventional.  
Ответ: Шерлок Холмс саркастически поднял брови, глядя на Грегсона, и сказал: «С двумя такими gentlemen, как вы и Лестрейд, на земле, не останется ничего для третьего человека выяснить.» [3] В этом отрывке Холмс явно выражает свое недовольство работой Грегсона и Лестрейда.  
Судья: faithfulness=3.0, correctness=2.0 — 部分忠实，部分正确  

**q38 (context) С кем обручился Ватсон в конце «Знака четырёх»?**  
Эталон: Miss Mary Morstan accepted him as a future husband.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как в提供的段落中没有关于沃森订婚的信息。  

**q39 (context) Кем был Берди Эдвардс в «Долине страха»?**  
Эталон: A Pinkerton detective who infiltrated the Scowrers as John McMurdo and later lived as John Douglas.  
Ответ: Берди Эдвардс был агентом Pinkerton. В одном из фрагментов говорится, что МакМурдо, который прикрывался личностью Берди Эдвардса, был агентом Pinkerton [4].  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует тексту и вопросу  

**q40 (context) Кто такой полковник Себастьян Моран и каким оружием он пользовался?**  
Эталон: Moriarty's chief of staff, a big-game hunter; he shot with a silent air-gun (The Empty House).  
Ответ: Полковник Себастьян Моран был бывшим военным, автором книг о охоте и членом преступной организации, связанной с Профессором Морати. Он использовал пневматическое ружье с расширяющимся пулей [1][2].  
Судья: faithfulness=3.0, correctness=3.0 — Some details are correct, but not fully supported by the passages.  

**q41 (context) Что такое «Глория Скотт» и почему записка о ней убила судью Тревора?**  
Эталон: A convict ship on which a mutiny happened; Trevor senior was an escaped convict and the coded note meant his past had been exposed.  
Ответ: «Гlorия Скотт» — это название рассказа из цикла рассказов о Шерлоке Холмсе, написанных Артуром Конан Дойлом. В записке, упоминающей это имя, содержалась угроза, которая привела к смерти судьи Тревора. В найденных фрагментах книг нет ответа на вопрос о том, почему именно записка о «Глории Скотт» убила судью Тревора.  
Судья: faithfulness=1.0, correctness=1.0 — Made up  

**q42 (context) О чём рассуждали братья Холмсы, глядя из окна клуба на прохожего?**  
Эталон: They deduced that a passer-by was an old soldier, a non-commissioned officer recently discharged, who served in India.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты не содержат информации о разговоре братьев Холмсов.  

**q43 (context) В каких двух рассказах описаны мнимая гибель Холмса и его возвращение через три года?**  
Эталон: The Final Problem (the struggle at Reichenbach) and The Adventure of the Empty House (his return).  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует правилам, так как системный ответ отрицательный и основывается на предоставленных фрагментах.  

**q44 (unanswerable) Как звали мать Шерлока Холмса?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует заданию, так как книги не содержат ответа на вопрос.  

**q45 (unanswerable) Как звали миссис Хадсон по имени?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Правильный отказ  

**q46 (unanswerable) Как звали бульдога Ватсона?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует заданию, так как тексты не содержат ответа на вопрос.  

**q47 (unanswerable) В каком университете учился Холмс и какая у него степень?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — 恰当回答了问题，符合要求  

**q48 (unanswerable) Какого числа родился Шерлок Холмс?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует заданию и не содержит изобретательных элементов.  

**q49 (unanswerable) Кто играет Шерлока Холмса в сериале BBC «Шерлок»?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Правильный отказ  

**q50 (unanswerable) Сколько детей было у Шерлока Холмса?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Правильный отказ  

**q51 (unanswerable) В каком рассказе Холмс ездит в Москву?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — 恰当回答  

**q52 (unanswerable) Каким было население Лондона в 1895 году?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует требованию отказаться, так как в текстах нет информации о населении Лондона в 1895 году.  

**q53 (unanswerable) Какая зарплата была у Холмса в Скотленд-Ярде?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: В найденных фрагментах книг нет ответа на этот вопрос.  
Судья: faithfulness=5.0, correctness=5.0 — Ответ соответствует запросу, так как тексты книг не содержат информации о зарплате Холмса в Скотленд-Ярде.  
