"""Генерирует data/eval/questions.jsonl — набор вопросов для оценки (составлен вручную по текстам книг).

Поля:
  type        — factoid | lookup | procedural | context | unanswerable
  question    — вопрос на английском (язык книг); question_ru — тот же вопрос по-русски (кросс-языковой режим)
  stories     — произведения, где лежит ответ (рассказ или повесть)
  evidence    — дословные фразы из текста, в которых содержится ответ: фрагмент релевантен, если содержит
                хотя бы одну (проверяется скриптом ниже: каждая фраза обязана найтись в указанном произведении)
  facts       — ключевые факты, которые должны быть в ответе (подстрока, варианты через «|»)
  answer      — эталонный ответ (для LLM-судьи)
"""
import json
from pathlib import Path

Q = []


def q(type_, en, ru, stories, evidence, facts, answer):
    Q.append({"id": f"q{len(Q) + 1:02d}", "type": type_, "question": en, "question_ru": ru, "stories": stories,
              "evidence": evidence, "facts": facts, "answer": answer})


STUDY, SIGN, HOUND, VALLEY = "a-study-in-scarlet", "the-sign-of-the-four", "the-hound-of-the-baskervilles", \
    "the-valley-of-fear"

# ---------- простые фактологические ----------
q("factoid", "At what address did Holmes and Watson take rooms together?",
  "По какому адресу Холмс и Ватсон сняли квартиру?",
  [STUDY], ["221B, Baker Street"], ["221B|221 B"], "At 221B Baker Street (A Study in Scarlet, ch. II).")
q("factoid", "Who is always 'the woman' to Sherlock Holmes?", "Кто для Шерлока Холмса всегда «та женщина»?",
  ["a-scandal-in-bohemia"], ["she is always the woman"], ["Irene Adler"],
  "Irene Adler (A Scandal in Bohemia).")
q("factoid", "What is the name of Sherlock Holmes's landlady?", "Как зовут квартирную хозяйку Шерлока Холмса?",
  ["the-adventure-of-the-dying-detective"], ["Mrs. Hudson, the landlady"], ["Hudson"], "Mrs. Hudson.")
q("factoid", "How much older than Sherlock is his brother Mycroft?", "На сколько лет Майкрофт старше Шерлока?",
  ["the-greek-interpreter"], ["Seven years my senior"], ["seven|7"], "Seven years (The Greek Interpreter).")
q("factoid", "Which club does Mycroft Holmes frequent?", "В каком клубе бывает Майкрофт Холмс?",
  ["the-greek-interpreter"], ["Diogenes Club"], ["Diogenes"], "The Diogenes Club.")
q("factoid", "Who does Holmes call 'the Napoleon of crime'?", "Кого Холмс называет «Наполеоном преступного мира»?",
  ["the-final-problem"], ["Napoleon of crime"], ["Moriarty"], "Professor Moriarty (The Final Problem).")
q("factoid", "At which waterfall did Holmes and Moriarty have their final struggle?",
  "У какого водопада произошла последняя схватка Холмса и Мориарти?",
  ["the-final-problem", "the-adventure-of-the-empty-house"], ["falls of Reichenbach", "brink of the fall"],
  ["Reichenbach"], "The Reichenbach Falls in Switzerland.")
q("factoid", "What word was written in blood on the wall in A Study in Scarlet?",
  "Какое слово было написано кровью на стене в «Этюде в багровых тонах»?",
  [STUDY], ["a single word— RACHE"], ["Rache"], "RACHE (German for 'revenge').")
q("factoid", "What killed Julia Stoner in The Speckled Band?", "Что убило Джулию Стоунер в «Пёстрой ленте»?",
  ["the-adventure-of-the-speckled-band"], ["swamp adder"], ["swamp adder|adder|snake"],
  "A swamp adder, the deadliest snake in India, sent through the ventilator by Dr. Grimesby Roylott.")
q("factoid", "Where was the blue carbuncle found?", "Где был найден голубой карбункул?",
  ["the-adventure-of-the-blue-carbuncle"], ["See what my wife found in its crop", "crop of a goose"],
  ["goose"], "In the crop of a Christmas goose.")
q("factoid", "Who was the ancestor whose wickedness began the curse of the Baskervilles?",
  "С какого предка началось проклятие Баскервилей?",
  [HOUND], ["Hugo Baskerville"], ["Hugo"], "Hugo Baskerville.")
q("factoid", "What instrument does Sherlock Holmes play?", "На каком инструменте играет Шерлок Холмс?",
  [STUDY, "the-adventure-of-the-empty-house", "the-adventure-of-the-mazarin-stone"],
  ["his violin", "the violin"], ["violin"], "The violin.")
q("factoid", "Where does Holmes keep his tobacco?", "Где Холмс хранит табак?",
  ["the-musgrave-ritual"], ["toe end of a Persian slipper"], ["Persian slipper|slipper"],
  "In the toe end of a Persian slipper (The Musgrave Ritual).")

# ---------- поиск конкретной информации ----------
q("lookup", "What was hidden inside one of the six busts of Napoleon?",
  "Что было спрятано в одном из шести бюстов Наполеона?",
  ["the-adventure-of-the-six-napoleons"], ["black pearl of the Borgias"], ["black pearl", "Borgia"],
  "The famous black pearl of the Borgias.")
q("lookup", "What job was Jabez Wilson given by the Red-Headed League?",
  "Какую работу Лига рыжих дала Джабезу Уилсону?",
  ["the-red-headed-league"], ["copy out the Encyclopædia Britannica"], ["Encyclop"],
  "To copy out the Encyclopædia Britannica in an office, so he would be away from his shop.")
q("lookup", "What were the criminals in The Red-Headed League really after?",
  "Что на самом деле нужно было преступникам в «Союзе рыжих»?",
  ["the-red-headed-league"], ["City and Suburban Bank"], ["bank"],
  "They were tunnelling from Wilson's pawnshop into the vault of the City and Suburban Bank to steal French gold.")
q("lookup", "Who used the dancing men code to send messages to Elsie Cubitt?",
  "Кто посылал Элси Кьюбит послания шифром пляшущих человечков?",
  ["the-adventure-of-the-dancing-men"], ["Abe Slaney"], ["Slaney"],
  "Abe Slaney, a Chicago gangster and her former fiancé.")
q("lookup", "What treasure was found by following the Musgrave Ritual?",
  "Какое сокровище нашли, расшифровав обряд дома Месгрейвов?",
  ["the-musgrave-ritual"], ["ancient crown of the kings of England"], ["crown"],
  "The ancient crown of the kings of England (of Charles I).")
q("lookup", "What was the curious incident of the dog in the night-time in Silver Blaze?",
  "В чём заключался «странный случай с собакой ночью» в «Серебряном»?",
  ["silver-blaze"], ["curious incident of the dog in the night-time"], ["nothing"],
  "The dog did nothing in the night-time — it did not bark, so the intruder was someone it knew.")
q("lookup", "Who cut off Victor Hatherley's thumb, and with what?",
  "Кто и чем отрубил большой палец Виктору Хезерли?",
  ["the-adventure-of-the-engineer-s-thumb"], ["A thing like a cleaver", "Colonel Lysander Stark"],
  ["Stark", "cleaver"], "Colonel Lysander Stark, with a heavy blade like a cleaver, as Hatherley hung from a window.")
q("lookup", "What is the Latin name of the poison in The Devil's Foot?",
  "Как по-латыни называется яд в «Дьяволовой ноге»?",
  ["the-adventure-of-the-devil-s-foot"], ["Radix pedis diaboli"], ["Radix pedis diaboli"],
  "Radix pedis diaboli — the devil's-foot root from West Africa.")
q("lookup", "What killed Fitzroy McPherson in The Lion's Mane?",
  "Что убило Фицроя Макферсона в «Львиной гриве»?",
  ["the-adventure-of-the-lion-s-mane"], ["Cyanea"], ["Cyanea|jelly"],
  "A jellyfish, Cyanea capillata (the lion's mane).")
q("lookup", "How was the hound made to glow in the dark?",
  "Почему собака Баскервилей светилась в темноте?",
  [HOUND], ["Phosphorus", "cunning preparation of it"], ["phosphorus"],
  "Its muzzle was smeared with a cunning preparation of phosphorus.")
q("lookup", "Who was Stapleton really?", "Кем на самом деле был Стэплтон?",
  [HOUND], ["son of that Rodger Baskerville"], ["Rodger|Baskerville"],
  "A Baskerville — the son of Rodger Baskerville, Sir Charles's younger brother.")
q("lookup", "Under what name did Holmes pose while catching the German agent Von Bork?",
  "Под каким именем Холмс работал против немецкого агента фон Борка?",
  ["his-last-bow-the-war-service-of-sherlock-holmes"], ["Altamont"], ["Altamont"],
  "As Altamont, an Irish-American.")

# ---------- процедурные (как было сделано) ----------
q("procedural", "How did Holmes deduce that Watson had been in Afghanistan?",
  "Как Холмс понял, что Ватсон был в Афганистане?",
  [STUDY], ["Here is a gentleman of a medical type"], ["medical", "military", "tropics", "arm"],
  "Medical type with a military air → army doctor; dark face but fair wrists → back from the tropics; haggard → "
  "hardship and sickness; stiff left arm → wounded; so: Afghanistan.")
q("procedural", "How did Holmes find out where Irene Adler hid the photograph?",
  "Как Холмс узнал, где Ирен Адлер спрятала фотографию?",
  ["a-scandal-in-bohemia"], ["smoke-rocket", "recess behind a sliding panel"], ["fire", "panel"],
  "He staged a false fire alarm with a smoke-rocket; she rushed to the photograph in a recess behind a sliding panel.")
q("procedural", "How did Holmes begin to decipher the dancing men?",
  "С чего Холмс начал расшифровку пляшущих человечков?",
  ["the-adventure-of-the-dancing-men"], ["most common letter in the English alphabet"], ["E", "common"],
  "By frequency: the commonest figure must be E, the most common letter in English.")
q("procedural", "How did Holmes survive his struggle with Moriarty at the falls?",
  "Как Холмс выжил в схватке с Мориарти у водопада?",
  ["the-adventure-of-the-empty-house"], ["baritsu, or the Japanese system of wrestling"], ["baritsu"],
  "He used baritsu (Japanese wrestling) to slip Moriarty's grip; Moriarty fell, Holmes climbed the cliff and hid.")
q("procedural", "How did Holmes make his illness convincing in The Dying Detective?",
  "Как Холмс сделал свою болезнь убедительной в «Шерлоке Холмсе при смерти»?",
  ["the-adventure-of-the-dying-detective"], ["three days neither food nor drink"], ["three days|3 days", "food"],
  "He fasted for three days (neither food nor drink) and used make-up, to fool Culverton Smith.")
q("procedural", "How did Dr. Roylott get the snake into his stepdaughter's room?",
  "Как доктор Ройлотт запускал змею в комнату падчерицы?",
  ["the-adventure-of-the-speckled-band"], ["dummy bell-ropes, and ventilators which do not ventilate"], ["ventilator", "bell"],
  "Through a ventilator into the next room; the snake climbed down a dummy bell-rope to the bed.")
q("procedural", "How did Holmes trace the stolen carbuncle back to the thief?",
  "Как Холмс вышел на вора голубого карбункула?",
  ["the-adventure-of-the-blue-carbuncle"], ["Breckinridge", "James Ryder"], ["Breckinridge", "Ryder"],
  "He followed the goose: Henry Baker → the Alpha Inn → the dealer Breckinridge in Covent Garden → "
  "Mrs. Oakshott → James Ryder, the hotel attendant.")
q("procedural", "How did Holmes force Jonas Oldacre out of hiding in The Norwood Builder?",
  "Как Холмс выманил Джонаса Олдейкра из укрытия?",
  ["the-adventure-of-the-norwood-builder"], ["join in the cry of ‘Fire!’"], ["fire"],
  "He set straw smoking in the corridor and had everyone shout 'Fire!', so Oldacre rushed out of his hidden room.")
q("procedural", "How did Neville St. Clair earn his money in The Man with the Twisted Lip?",
  "Как Невилл Сент-Клер зарабатывал деньги в «Человеке с рассечённой губой»?",
  ["the-man-with-the-twisted-lip"], ["Hugh Boone"], ["beg", "Boone"],
  "By begging in the City disguised as the crippled beggar Hugh Boone.")

# ---------- понимание контекста (перефраз, рассуждение, несколько мест) ----------
q("context", "Where were Holmes and Watson first introduced?",
  "Где познакомились Холмс и Ватсон?",
  [STUDY], ["chemical laboratory up at the hospital", "young Stamford"], ["Stamford", "hospital|laboratory"],
  "In the chemical laboratory at the hospital (Bart's), introduced by young Stamford.")
q("context", "What principle does Holmes state about eliminating the impossible?",
  "Какой принцип Холмс формулирует про исключение невозможного?",
  [SIGN], ["when you have eliminated the impossible"], ["improbable", "truth"],
  "When you have eliminated the impossible, whatever remains, however improbable, must be the truth.")
q("context", "What is Holmes's opinion of Gregson and Lestrade?",
  "Что Холмс думает о Грегсоне и Лестрейде?",
  [STUDY], ["pick of a bad lot"], ["pick of a bad lot|bad lot"],
  "They are the pick of a bad lot — the best of Scotland Yard, quick and energetic but conventional.")
q("context", "Whom did Watson become engaged to at the end of The Sign of the Four?",
  "С кем обручился Ватсон в конце «Знака четырёх»?",
  [SIGN], ["accept me as a husband in prospective"], ["Morstan"],
  "Miss Mary Morstan accepted him as a future husband.")
q("context", "Who was Birdy Edwards in The Valley of Fear?", "Кем был Берди Эдвардс в «Долине страха»?",
  [VALLEY], ["Birdy Edwards"], ["Pinkerton", "McMurdo|Douglas"],
  "A Pinkerton detective who infiltrated the Scowrers as John McMurdo and later lived as John Douglas.")
q("context", "Who was Colonel Sebastian Moran and what weapon did he use?",
  "Кто такой полковник Себастьян Моран и каким оружием он пользовался?",
  ["the-adventure-of-the-empty-house"], ["Colonel Sebastian Moran", "air-gun"], ["Moran", "air-gun|air gun"],
  "Moriarty's chief of staff, a big-game hunter; he shot with a silent air-gun (The Empty House).")
q("context", "What was the Gloria Scott, and why did the message about it kill Justice Trevor?",
  "Что такое «Глория Скотт» и почему записка о ней убила судью Тревора?",
  ["the-gloria-scott"], ["case of the Gloria Scott"], ["ship|barque|convict"],
  "A convict ship on which a mutiny happened; Trevor senior was an escaped convict and the coded note meant his "
  "past had been exposed.")
q("context", "What did the two Holmes brothers argue about when they first observed a man from the club window?",
  "О чём рассуждали братья Холмсы, глядя из окна клуба на прохожего?",
  ["the-greek-interpreter"], ["An old soldier, I perceive"], ["soldier", "India"],
  "They deduced that a passer-by was an old soldier, a non-commissioned officer recently discharged, who served in India.")
q("context", "Which two stories describe Holmes's apparent death and his return three years later?",
  "В каких двух рассказах описаны мнимая гибель Холмса и его возвращение через три года?",
  ["the-final-problem", "the-adventure-of-the-empty-house"], ["Napoleon of crime", "baritsu"],
  ["Final Problem", "Empty House"],
  "The Final Problem (the struggle at Reichenbach) and The Adventure of the Empty House (his return).")

# ---------- нет ответа в книгах ----------
for en, ru in [
    ("What is the name of Sherlock Holmes's mother?", "Как звали мать Шерлока Холмса?"),
    ("What is Mrs. Hudson's first name?", "Как звали миссис Хадсон по имени?"),
    ("What is the name of Watson's bull pup?", "Как звали бульдога Ватсона?"),
    ("Which university did Holmes study at, and what was his degree?",
     "В каком университете учился Холмс и какая у него степень?"),
    ("On what date was Sherlock Holmes born?", "Какого числа родился Шерлок Холмс?"),
    ("Who plays Sherlock Holmes in the BBC series Sherlock?", "Кто играет Шерлока Холмса в сериале BBC «Шерлок»?"),
    ("How many children did Sherlock Holmes have?", "Сколько детей было у Шерлока Холмса?"),
    ("In which story does Holmes travel to Moscow?", "В каком рассказе Холмс ездит в Москву?"),
    ("What was the population of London in 1895?", "Каким было население Лондона в 1895 году?"),
    ("What was Holmes's salary at Scotland Yard?", "Какая зарплата была у Холмса в Скотленд-Ярде?"),
]:
    q("unanswerable", en, ru, [], [], [], "The books do not contain this — the system must refuse.")

if __name__ == "__main__":
    out = Path(__file__).with_name("questions.jsonl")
    with out.open("w", encoding="utf-8") as f:
        for r in Q:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(Q), "вопросов →", out)
