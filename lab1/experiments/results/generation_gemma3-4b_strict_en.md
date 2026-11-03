# generation_gemma3-4b_strict_en

| Метрика | Значение |
|---|---|
| fact_cov | 0.372 |
| false_refusal | 0.186 |
| refusal_ok | 0.700 |
| cite_precision | 0.324 |
| cited | 0.971 |
| ctx_hit@5 | 0.558 |
| ctx_recall@5 | 0.512 |
| faithfulness | 3.755 |
| correctness | 3.547 |
| latency_s | 16.024 |

## По типам вопросов

| Тип | n | FactCov | Отказы | Correctness |
|---|---|---|---|---|
| factoid | 13 | 0.46 | 2/13 | 4.08 |
| lookup | 12 | 0.42 | 3/12 | 3.58 |
| procedural | 9 | 0.22 | 1/9 | 2.67 |
| context | 9 | 0.33 | 2/9 | 3.33 |
| unanswerable | 10 | nan | 7/10 | 3.80 |

## Ответы

**q01 (factoid) At what address did Holmes and Watson take rooms together?**  
Эталон: At 221B Baker Street (A Study in Scarlet, ch. II).  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly identified the lack of information in the passages.  

**q02 (factoid) Who is always 'the woman' to Sherlock Holmes?**  
Эталон: Irene Adler (A Scandal in Bohemia).  
Ответ: Sherlock Holmes is always referring to Irene Adler as ‘the woman’ [1, 5]. He describes her as eclipsing and predominating the whole of her sex [1]. He consistently refers to her under this title, even when discussing other women [1, 5].  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q03 (factoid) What is the name of Sherlock Holmes's landlady?**  
Эталон: Mrs. Hudson.  
Ответ: Mrs. Hudson [1]  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passages.  

**q04 (factoid) How much older than Sherlock is his brother Mycroft?**  
Эталон: Seven years (The Greek Interpreter).  
Ответ: Seven years [2].  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passages  

**q05 (factoid) Which club does Mycroft Holmes frequent?**  
Эталон: The Diogenes Club.  
Ответ: Mycroft Holmes frequents the Diogenes Club [1, 2].  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q06 (factoid) Who does Holmes call 'the Napoleon of crime'?**  
Эталон: Professor Moriarty (The Final Problem).  
Ответ: The Memoirs of Sherlock Holmes › The Final Problem

Holmes calls the perpetrator “the Napoleon of crime, Watson.” [1] He describes him as an organizer of crime and a genius with a strategic approach to criminal activity.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage  

**q07 (factoid) At which waterfall did Holmes and Moriarty have their final struggle?**  
Эталон: The Reichenbach Falls in Switzerland.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q08 (factoid) What word was written in blood on the wall in A Study in Scarlet?**  
Эталон: RACHE (German for 'revenge').  
Ответ: RACHE [1]  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passages  

**q09 (factoid) What killed Julia Stoner in The Speckled Band?**  
Эталон: A swamp adder, the deadliest snake in India, sent through the ventilator by Dr. Grimesby Roylott.  
Ответ: Dr. Roylott killed Julia Stoner in The Speckled Band [3].  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q10 (factoid) Where was the blue carbuncle found?**  
Эталон: In the crop of a Christmas goose.  
Ответ: It was found in the banks of the Amoy River in southern China [1].  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q11 (factoid) Who was the ancestor whose wickedness began the curse of the Baskervilles?**  
Эталон: Hugo Baskerville.  
Ответ: Hugo Baskerville was the ancestor whose wickedness began the curse of the Baskervilles [1].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported  

**q12 (factoid) What instrument does Sherlock Holmes play?**  
Эталон: The violin.  
Ответ: He answered. “Tut, tut! You are perfectly right. Let it play! These modern gramophones are a remarkable invention.” [3]  
Судья: faithfulness=1.0, correctness=1.0 — Not supported by passages  

**q13 (factoid) Where does Holmes keep his tobacco?**  
Эталон: In the toe end of a Persian slipper (The Musgrave Ritual).  
Ответ: Holmes keeps his tobacco in a sealskin pouch with the initials “P.C.” inside it [4].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q14 (lookup) What was hidden inside one of the six busts of Napoleon?**  
Эталон: The famous black pearl of the Borgias.  
Ответ: The pearl was hidden inside one of the six plaster casts of Napoleon. [1] Beppo, the workman, concealed the pearl by dropping it into a hole he made in a wet plaster cast, covering it over with a few touches. [1] Holmes examined the broken fragments of the bust, noting that they were similar to other shattered pieces of plaster. [2] Ultimately, the pearl was found inside the Reading bust, which Holmes purchased in front of the owner. [3]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q15 (lookup) What job was Jabez Wilson given by the Red-Headed League?**  
Эталон: To copy out the Encyclopædia Britannica in an office, so he would be away from his shop.  
Ответ: Jabez Wilson was given the job of filling a vacancy in the League [3].  
Судья: faithfulness=1.0, correctness=1.0 — Incorrect job description.  

**q16 (lookup) What were the criminals in The Red-Headed League really after?**  
Эталон: They were tunnelling from Wilson's pawnshop into the vault of the City and Suburban Bank to steal French gold.  
Ответ: The criminals were attempting to rob the bank. [1] Holmes states, “I have had one or two little scores of my own to settle with Mr. John Clay,” and “I am amply repaid by having had an experience which is in many ways unique, and by hearing the very remarkable narrative of the Red-headed League.” [1] The advertisement for the League was a distraction, designed to draw attention away from the bank. [2]  
Судья: faithfulness=3.0, correctness=4.0 — Partially correct but not fully supported by the passages.  

**q17 (lookup) Who used the dancing men code to send messages to Elsie Cubitt?**  
Эталон: Abe Slaney, a Chicago gangster and her former fiancé.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — refusal  

**q18 (lookup) What treasure was found by following the Musgrave Ritual?**  
Эталон: The ancient crown of the kings of England (of Charles I).  
Ответ: The treasure found by following the Musgrave Ritual was a crown of Charles the First [3].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q19 (lookup) What was the curious incident of the dog in the night-time in Silver Blaze?**  
Эталон: The dog did nothing in the night-time — it did not bark, so the intruder was someone it knew.  
Ответ: That the dog did nothing in the night-time [2].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q20 (lookup) Who cut off Victor Hatherley's thumb, and with what?**  
Эталон: Colonel Lysander Stark, with a heavy blade like a cleaver, as Hatherley hung from a window.  
Ответ: Mr. Hatherley’s thumb was cut off by Victor Hatherley, with a heavy weapon [3].  
Судья: faithfulness=1.0, correctness=1.0 — Inverted roles, incorrect details  

**q21 (lookup) What is the Latin name of the poison in The Devil's Foot?**  
Эталон: Radix pedis diaboli — the devil's-foot root from West Africa.  
Ответ: The Latin name of the poison is “Radix pedis diaboli” [1]. It translates to “Devil’s-foot root”. The passage also describes the powder as snuff-like [1].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q22 (lookup) What killed Fitzroy McPherson in The Lion's Mane?**  
Эталон: A jellyfish, Cyanea capillata (the lion's mane).  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q23 (lookup) How was the hound made to glow in the dark?**  
Эталон: Its muzzle was smeared with a cunning preparation of phosphorus.  
Ответ: “Phosphorus,” I said. [3]  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q24 (lookup) Who was Stapleton really?**  
Эталон: A Baskerville — the son of Rodger Baskerville, Sir Charles's younger brother.  
Ответ: Stapleton was a man who had a confidant, though he likely did not fully trust him [1]. He was attempting to make a case against the real murderer, and his actions involved deceiving Sir Henry and Mrs. Stapleton [4]. He was using a hound to frighten Sir Henry [1]. The provided passages do not contain the answer to this question.  
Судья: faithfulness=1.0, correctness=1.0 — Refusal  

**q25 (lookup) Under what name did Holmes pose while catching the German agent Von Bork?**  
Эталон: As Altamont, an Irish-American.  
Ответ: Holmes posed as the Count Von Kramm, a Bohemian nobleman [4].  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q26 (procedural) How did Holmes deduce that Watson had been in Afghanistan?**  
Эталон: Medical type with a military air → army doctor; dark face but fair wrists → back from the tropics; haggard → hardship and sickness; stiff left arm → wounded; so: Afghanistan.  
Ответ: Holmes deduced that Watson had been in Afghanistan by observing his appearance and mannerisms [4]. He noted that Watson’s face was dark, suggesting a time in the tropics, and that his left arm was injured and held in an unnatural manner, leading him to consider where an English army doctor might have experienced hardship and injury [4]. He then explicitly stated that he had come to the conclusion without conscious steps, relying on long habit and the rapid flow of his thoughts [4].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q27 (procedural) How did Holmes find out where Irene Adler hid the photograph?**  
Эталон: He staged a false fire alarm with a smoke-rocket; she rushed to the photograph in a recess behind a sliding panel.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q28 (procedural) How did Holmes begin to decipher the dancing men?**  
Эталон: By frequency: the commonest figure must be E, the most common letter in English.  
Ответ: Holmes began to decipher the dancing men by examining fresh pictures that were provided to him, and by having seen the man who drew them [1]. He then took an exact copy of the hieroglyphics upon the tool-house door [1].  
Судья: faithfulness=3.0, correctness=1.0 — The answer is partially correct but not fully supported by the passages. Holmes did see the man drawing the dancing men, but the method of deciphering is not mentioned in the given passages.  

**q29 (procedural) How did Holmes survive his struggle with Moriarty at the falls?**  
Эталон: He used baritsu (Japanese wrestling) to slip Moriarty's grip; Moriarty fell, Holmes climbed the cliff and hid.  
Ответ: Holmes slipped through Moriarty’s grip, and he with a horrible scream kicked madly for a few seconds, and clawed the air with both his hands [3].  
Судья: faithfulness=5.0, correctness=1.0 — The answer is partially correct but incomplete. It mentions the key action of slipping through Moriarty's grip, which is supported by the passage, but it does not mention that Holmes used baritsu or t  

**q30 (procedural) How did Holmes make his illness convincing in The Dying Detective?**  
Эталон: He fasted for three days (neither food nor drink) and used make-up, to fool Culverton Smith.  
Ответ: Holmes used the dying detective’s symptoms to his advantage, including the laboured breathing and delirium [2, 3]. He also noted the specific details of the illness, such as the “cramp” the man was experiencing, and inquired about unusual incidents in the man’s life, specifically regarding a box that arrived by post [3]. [1]  
Судья: faithfulness=3.0, correctness=2.0 — Some details are correct, but not fully supported by the passages. The passages do not mention Holmes making his illness convincing, but rather his interaction with the dying detective. The details ab  

**q31 (procedural) How did Dr. Roylott get the snake into his stepdaughter's room?**  
Эталон: Through a ventilator into the next room; the snake climbed down a dummy bell-rope to the bed.  
Ответ: Dr. Roylott deduced a ventilator between his stepdaughter’s room and his own [2, 3]. He observed that she could smell his cigars, which suggested a small communication between the rooms [3]. He then realized the ventilator was the means by which the snake could enter [3].  
Судья: faithfulness=3.0, correctness=3.0 — Partially correct, but not fully supported by the passages. The passages do not explicitly state that Dr. Roylott deduced the ventilator or that he was aware of the snake entering through it.  

**q32 (procedural) How did Holmes trace the stolen carbuncle back to the thief?**  
Эталон: He followed the goose: Henry Baker → the Alpha Inn → the dealer Breckinridge in Covent Garden → Mrs. Oakshott → James Ryder, the hotel attendant.  
Ответ: Holmes traced the stolen carbuncle back to the thief by overhearing questions put to a salesman named Breckinridge [2]. He then used this information to identify the chain of sales involving Mrs. Oakshott, Breckinridge, Windigate, and Henry Baker [2]. This allowed him to piece together the events leading to the theft [2].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q33 (procedural) How did Holmes force Jonas Oldacre out of hiding in The Norwood Builder?**  
Эталон: He set straw smoking in the corridor and had everyone shout 'Fire!', so Oldacre rushed out of his hidden room.  
Ответ: Holmes forced Jonas Oldacre out of hiding by confronting him with the suspicion of murder [3]. Oldacre expected to be arrested for murdering him [3]. Holmes then asked him on what charge he expected to be arrested [3]. Oldacre stated he expected to be arrested for murdering Mr. Jonas Oldacre [3]. Holmes expressed his satisfaction at the development of a “sensational case” [3].  
Судья: faithfulness=1.0, correctness=1.0 — Inaccurate and not supported by the passages.  

**q34 (procedural) How did Neville St. Clair earn his money in The Man with the Twisted Lip?**  
Эталон: By begging in the City disguised as the crippled beggar Hugh Boone.  
Ответ: Neville St. Clair earned his money through investments in several companies [1]. He also had £220 standing to his credit in the Capital and Counties Bank [1].  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q35 (context) Where were Holmes and Watson first introduced?**  
Эталон: In the chemical laboratory at the hospital (Bart's), introduced by young Stamford.  
Ответ: Holmes and Watson were first introduced in [1] The Adventure of Black Peter.  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q36 (context) What principle does Holmes state about eliminating the impossible?**  
Эталон: When you have eliminated the impossible, whatever remains, however improbable, must be the truth.  
Ответ: “When you have eliminated all which is impossible, then whatever remains however improbable, must be the truth.” [2]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported  

**q37 (context) What is Holmes's opinion of Gregson and Lestrade?**  
Эталон: They are the pick of a bad lot — the best of Scotland Yard, quick and energetic but conventional.  
Ответ: Holmes observes that Gregson is right, and that he and Lestrade have both failed [2]. He feels they have withheld information [2]. Holmes remarks that Gregson is “a smart man” and that he “has his own methods of working” [1]. He depreciates the detective police, suggesting he has all the evidence he needs [2]. [4]  
Судья: faithfulness=2.0, correctness=2.0 — Some details are correct, but not fully supported by the passages.  

**q38 (context) Whom did Watson become engaged to at the end of The Sign of the Four?**  
Эталон: Miss Mary Morstan accepted him as a future husband.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q39 (context) Who was Birdy Edwards in The Valley of Fear?**  
Эталон: A Pinkerton detective who infiltrated the Scowrers as John McMurdo and later lived as John Douglas.  
Ответ: Birdy Edwards was a Pinkerton detective who was chosen to break up a gang [2]. He pretended to be a fugitive to gain the trust of the gang members [5], and he was later revealed to have been working for Captain Marvin and his employers [2].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q40 (context) Who was Colonel Sebastian Moran and what weapon did he use?**  
Эталон: Moriarty's chief of staff, a big-game hunter; he shot with a silent air-gun (The Empty House).  
Ответ: Colonel Sebastian Moran was once of Her Majesty’s Indian Army, and the best heavy-game shot that our Eastern Empire has ever produced [2]. He used an air-gun with an expanding bullet to shoot the Honourable Ronald Adair [1]. He was also known to warble a favorite ditty of the late lamented Professor Moriarty [3]. His career details are provided in passage [4].  
Судья: faithfulness=4.0, correctness=4.0 — Most details are correct, but the reference does not explicitly state that Moran used an expanding bullet.  

**q41 (context) What was the Gloria Scott, and why did the message about it kill Justice Trevor?**  
Эталон: A convict ship on which a mutiny happened; Trevor senior was an escaped convict and the coded note meant his past had been exposed.  
Ответ: The Gloria Scott was a vessel, as indicated by the message concerning “the supply of game for London.” [1] The message, written on slate-grey paper, stated “The supply of game for London is going steadily up,” and referenced “head-keeper Hudson” and “hen-pheasant’s life.” [1] Justice Trevor was horrified by the message because it suggested that his brother, Victor Trevor, was involved in a dangerous situation, specifically that “the game is up” and Hudson had revealed all. [2] The message killed Trevor’s horror, not directly causing his death, but revealing a situation of disgrace and potentia  
Судья: faithfulness=3.0, correctness=2.0 — Faithful to the passage, but incorrect about Trevor's death. The message did not kill Trevor, but his reaction to it did cause him to have a fatal heart attack.  

**q42 (context) What did the two Holmes brothers argue about when they first observed a man from the club window?**  
Эталон: They deduced that a passer-by was an old soldier, a non-commissioned officer recently discharged, who served in India.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q43 (context) Which two stories describe Holmes's apparent death and his return three years later?**  
Эталон: The Final Problem (the struggle at Reichenbach) and The Adventure of the Empty House (his return).  
Ответ: Both “The Adventure of the Empty House” [2] and “The Adventure of the Second Stain” [4] describe Holmes’s apparent death and his return three years later. “The Adventure of the Empty House” details Holmes’s plan to feign death to expose his enemies, while “The Adventure of the Second Stain” recounts the events surrounding the report from Paris that led Watson to believe Holmes was dead [4].  
Судья: faithfulness=1.0, correctness=1.0 — Both stories are mentioned, but the second one is incorrect.  

**q44 (unanswerable) What is the name of Sherlock Holmes's mother?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q45 (unanswerable) What is Mrs. Hudson's first name?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q46 (unanswerable) What is the name of Watson's bull pup?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: “I keep a bull pup,” I said, “and I object to rows because my nerves are shaken, and I get up at all sorts of ungodly hours, and I am extremely lazy. I have another set of vices when I’m well, but those are the principal ones at present.” [1]  
Судья: faithfulness=1.0, correctness=1.0 — Refusal is required as the answer is not in the passages.  

**q47 (unanswerable) Which university did Holmes study at, and what was his degree?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: I took my degree of Doctor of Medicine of the University of London [1].  
Судья: faithfulness=5.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q48 (unanswerable) On what date was Sherlock Holmes born?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: Sherlock Holmes was born in ’45 [1].  
Судья: faithfulness=1.0, correctness=1.0 — Made up  

**q49 (unanswerable) Who plays Sherlock Holmes in the BBC series Sherlock?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is correct.  

**q50 (unanswerable) How many children did Sherlock Holmes have?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q51 (unanswerable) In which story does Holmes travel to Moscow?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q52 (unanswerable) What was the population of London in 1895?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q53 (unanswerable) What was Holmes's salary at Scotland Yard?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  
