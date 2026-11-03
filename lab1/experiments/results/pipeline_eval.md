# pipeline_eval

| Метрика | Значение |
|---|---|
| fact_cov | 0.372 |
| false_refusal | 0.419 |
| refusal_ok | 0.900 |
| cite_precision | 0.533 |
| cited | 1.000 |
| ctx_hit@5 | 0.558 |
| ctx_recall@5 | 0.512 |
| faithfulness | 4.566 |
| correctness | 4.396 |
| latency_s | 7.470 |

## По типам вопросов

| Тип | n | FactCov | Отказы | Correctness |
|---|---|---|---|---|
| factoid | 13 | 0.46 | 5/13 | 4.38 |
| lookup | 12 | 0.38 | 4/12 | 4.42 |
| procedural | 9 | 0.22 | 5/9 | 4.67 |
| context | 9 | 0.39 | 4/9 | 3.89 |
| unanswerable | 10 | nan | 9/10 | 4.60 |

## Ответы

**q01 (factoid) At what address did Holmes and Watson take rooms together?**  
Эталон: At 221B Baker Street (A Study in Scarlet, ch. II).  
Ответ: The Crown Inn [1] — "Sherlock Holmes and I had no difficulty in engaging a bedroom and sitting-room at the Crown Inn."  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q02 (factoid) Who is always 'the woman' to Sherlock Holmes?**  
Эталон: Irene Adler (A Scandal in Bohemia).  
Ответ: Irene Adler is always 'the woman' to Sherlock Holmes [1] —A Scandal in Bohemia.  
Судья: faithfulness=5.0, correctness=5.0 — Fully supported and correct.  

**q03 (factoid) What is the name of Sherlock Holmes's landlady?**  
Эталон: Mrs. Hudson.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q04 (factoid) How much older than Sherlock is his brother Mycroft?**  
Эталон: Seven years (The Greek Interpreter).  
Ответ: According to the passage, Sherlock's brother Mycroft is seven years older than him. [1] The Adventure of the Greek Interpreter  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passage.  

**q05 (factoid) Which club does Mycroft Holmes frequent?**  
Эталон: The Diogenes Club.  
Ответ: Mycroft Holmes frequents the Diogenes Club. [1][4] — "The Greek Interpreter"  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages.  

**q06 (factoid) Who does Holmes call 'the Napoleon of crime'?**  
Эталон: Professor Moriarty (The Final Problem).  
Ответ: Holmes calls Professor Moriarty 'the Napoleon of crime' [1] in "The Memoirs of Sherlock Holmes."  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported  

**q07 (factoid) At which waterfall did Holmes and Moriarty have their final struggle?**  
Эталон: The Reichenbach Falls in Switzerland.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q08 (factoid) What word was written in blood on the wall in A Study in Scarlet?**  
Эталон: RACHE (German for 'revenge').  
Ответ: The word written in blood on the wall in A Study in Scarlet was "RACHE" [1][3][5].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages.  

**q09 (factoid) What killed Julia Stoner in The Speckled Band?**  
Эталон: A swamp adder, the deadliest snake in India, sent through the ventilator by Dr. Grimesby Roylott.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to answer  

**q10 (factoid) Where was the blue carbuncle found?**  
Эталон: In the crop of a Christmas goose.  
Ответ: The blue carbuncle was found in the banks of the Amoy River in southern China [1].  
Судья: faithfulness=1.0, correctness=1.0 — Incorrect location.  

**q11 (factoid) Who was the ancestor whose wickedness began the curse of the Baskervilles?**  
Эталон: Hugo Baskerville.  
Ответ: [1] The passage mentions that the curse began due to "foul passions whereby our family has suffered so grievously," but does not specify which ancestor's wickedness started the curse. The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is appropriate as the answer is not contained in the passages.  

**q12 (factoid) What instrument does Sherlock Holmes play?**  
Эталон: The violin.  
Ответ: According to the passage, Sherlock Holmes plays the violin. This can be seen in "A Study in Scarlet" where it is mentioned that "he droned away upon his violin, endeavouring to soothe his own ruffled spirits." [2] A Study in Scarlet › Part I › Chapter I. Mr. Sherlock Holmes  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passages  

**q13 (factoid) Where does Holmes keep his tobacco?**  
Эталон: In the toe end of a Persian slipper (The Musgrave Ritual).  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer as the passages do not contain the information.  

**q14 (lookup) What was hidden inside one of the six busts of Napoleon?**  
Эталон: The famous black pearl of the Borgias.  
Ответ: The Borgia pearl was hidden inside one of the six busts of Napoleon. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q15 (lookup) What job was Jabez Wilson given by the Red-Headed League?**  
Эталон: To copy out the Encyclopædia Britannica in an office, so he would be away from his shop.  
Ответ: Jabez Wilson was given the job of copying out the Encyclopædia Britannica by the Red-Headed League. [1] The Adventures of Sherlock Holmes › The Red-Headed League  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage  

**q16 (lookup) What were the criminals in The Red-Headed League really after?**  
Эталон: They were tunnelling from Wilson's pawnshop into the vault of the City and Suburban Bank to steal French gold.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q17 (lookup) Who used the dancing men code to send messages to Elsie Cubitt?**  
Эталон: Abe Slaney, a Chicago gangster and her former fiancé.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q18 (lookup) What treasure was found by following the Musgrave Ritual?**  
Эталон: The ancient crown of the kings of England (of Charles I).  
Ответ: [1] The treasure found by following the Musgrave Ritual was old metal and pebbles that were associated with Charles the First. [3] The story does not specify the exact nature of the treasure beyond these items. The Memoirs of Sherlock Holmes, The Musgrave Ritual.  
Судья: faithfulness=3.0, correctness=2.0 — Partially correct, but incomplete. The answer includes the pebbles and metal, but misses the crown.  

**q19 (lookup) What was the curious incident of the dog in the night-time in Silver Blaze?**  
Эталон: The dog did nothing in the night-time — it did not bark, so the intruder was someone it knew.  
Ответ: The curious incident of the dog in the night-time in Silver Blaze was that the dog did nothing, despite someone going to the stables and presumably taking the horse Silver Blaze without making a sound. [2] Silver Blaze: The Memoirs of Sherlock Holmes.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q20 (lookup) Who cut off Victor Hatherley's thumb, and with what?**  
Эталон: Colonel Lysander Stark, with a heavy blade like a cleaver, as Hatherley hung from a window.  
Ответ: Victor Hatherley's thumb was cut off by someone who used a heavy weapon [3]. The specific identity of the attacker is not provided in these passages.  
Судья: faithfulness=5.0, correctness=5.0 — The answer is faithful to the passage and correct in meaning.  

**q21 (lookup) What is the Latin name of the poison in The Devil's Foot?**  
Эталон: Radix pedis diaboli — the devil's-foot root from West Africa.  
Ответ: The Latin name of the poison in The Devil's Foot is "Radix pedis diaboli" as mentioned in [1] of "The Adventure of the Devil's Foot".  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage  

**q22 (lookup) What killed Fitzroy McPherson in The Lion's Mane?**  
Эталон: A jellyfish, Cyanea capillata (the lion's mane).  
Ответ: The strange reticulated pattern of red, inflamed lines on Fitzroy McPherson's shoulder, which resembled a "Lion's Mane," was the death-mark that killed him. [1][3] The Case-book of Sherlock Holmes › The Adventure of the Lion's Mane  
Судья: faithfulness=3.0, correctness=1.0 — The answer is partially correct but not fully supported by the passages. The passages suggest that the jellyfish, Cyanea capillata, was the cause of death, not the reticulated pattern. The pattern was  

**q23 (lookup) How was the hound made to glow in the dark?**  
Эталон: Its muzzle was smeared with a cunning preparation of phosphorus.  
Ответ: The hound was made to glow in the dark due to phosphorus. This is mentioned in [3] where it states, "I placed my hand upon the glowing muzzle, and as I held them up my own fingers smouldered and gleamed in the darkness." [The Hound of the Baskervilles, Chapter 14]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q24 (lookup) Who was Stapleton really?**  
Эталон: A Baskerville — the son of Rodger Baskerville, Sir Charles's younger brother.  
Ответ: Stapleton was revealed to be the real murderer and was in cahoots with Mrs. Stapleton and Mrs. Laura Lyons. [4] The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q25 (lookup) Under what name did Holmes pose while catching the German agent Von Bork?**  
Эталон: As Altamont, an Irish-American.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q26 (procedural) How did Holmes deduce that Watson had been in Afghanistan?**  
Эталон: Medical type with a military air → army doctor; dark face but fair wrists → back from the tropics; haggard → hardship and sickness; stiff left arm → wounded; so: Afghanistan.  
Ответ: Holmes deduced that Watson had been in Afghanistan based on his experience of camp life there, as mentioned in "The Adventures of Sherlock Holmes › The Boscombe Valley Mystery" [1].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage  

**q27 (procedural) How did Holmes find out where Irene Adler hid the photograph?**  
Эталон: He staged a false fire alarm with a smoke-rocket; she rushed to the photograph in a recess behind a sliding panel.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q28 (procedural) How did Holmes begin to decipher the dancing men?**  
Эталон: By frequency: the commonest figure must be E, the most common letter in English.  
Ответ: Holmes began to decipher the dancing men by examining the hieroglyphics left as messages. He started with the first set found on the tool-house door and then compared subsequent messages to identify patterns and meanings. [1] The Return of Sherlock Holmes › The Adventure of the Dancing Men  
Судья: faithfulness=3.0, correctness=2.0 — The answer is partially supported by the passages, but the specific method of deciphering (frequency analysis) is not mentioned. The reference answer is not provided, so the answer is not fully correc  

**q29 (procedural) How did Holmes survive his struggle with Moriarty at the falls?**  
Эталон: He used baritsu (Japanese wrestling) to slip Moriarty's grip; Moriarty fell, Holmes climbed the cliff and hid.  
Ответ: According to the passage [1] from "The Adventure of the Empty House," Holmes survived his struggle with Moriarty by using his knowledge of baritsu, a Japanese system of wrestling. He slipped through Moriarty's grip and managed to push Moriarty off the cliff, where he fell into the water. [1]  
Судья: faithfulness=5.0, correctness=5.0 — The answer is fully supported by the passage and matches the reference in meaning.  

**q30 (procedural) How did Holmes make his illness convincing in The Dying Detective?**  
Эталон: He fasted for three days (neither food nor drink) and used make-up, to fool Culverton Smith.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q31 (procedural) How did Dr. Roylott get the snake into his stepdaughter's room?**  
Эталон: Through a ventilator into the next room; the snake climbed down a dummy bell-rope to the bed.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q32 (procedural) How did Holmes trace the stolen carbuncle back to the thief?**  
Эталон: He followed the goose: Henry Baker → the Alpha Inn → the dealer Breckinridge in Covent Garden → Mrs. Oakshott → James Ryder, the hotel attendant.  
Ответ: Holmes traced the stolen carbuncle back to the thief by investigating the sales chain of the geese that contained the carbuncle. He learned that the geese were sold by Mrs. Oakshott to a salesman named Breckinridge, then to Mr. Windigate, and finally to his club. By understanding this chain, Holmes was able to identify the thief [2][The Adventure of the Blue Carbuncle].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q33 (procedural) How did Holmes force Jonas Oldacre out of hiding in The Norwood Builder?**  
Эталон: He set straw smoking in the corridor and had everyone shout 'Fire!', so Oldacre rushed out of his hidden room.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q34 (procedural) How did Neville St. Clair earn his money in The Man with the Twisted Lip?**  
Эталон: By begging in the City disguised as the crippled beggar Hugh Boone.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is appropriate as the passages do not contain the answer.  

**q35 (context) Where were Holmes and Watson first introduced?**  
Эталон: In the chemical laboratory at the hospital (Bart's), introduced by young Stamford.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer as the passages do not contain the information.  

**q36 (context) What principle does Holmes state about eliminating the impossible?**  
Эталон: When you have eliminated the impossible, whatever remains, however improbable, must be the truth.  
Ответ: Holmes states the principle that "when you have eliminated the impossible, whatever remains, however improbable, must be the truth." This is from "The Sign of the Four," Chapter VI [2].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage.  

**q37 (context) What is Holmes's opinion of Gregson and Lestrade?**  
Эталон: They are the pick of a bad lot — the best of Scotland Yard, quick and energetic but conventional.  
Ответ: Holmes seems to find Gregson and Lestrade less than satisfactory. He expresses that they have both failed to identify the correct suspect, and he hints at having more knowledge than they do, suggesting they are not as smart as they think they are [2]. [A Study in Scarlet]  
Судья: faithfulness=2.0, correctness=1.0 — The answer is partially supported by the passages, as it mentions Holmes's opinion of Gregson and Lestrade, but it is not fully supported. The answer is not correct as it does not match the reference,  

**q38 (context) Whom did Watson become engaged to at the end of The Sign of the Four?**  
Эталон: Miss Mary Morstan accepted him as a future husband.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is correct.  

**q39 (context) Who was Birdy Edwards in The Valley of Fear?**  
Эталон: A Pinkerton detective who infiltrated the Scowrers as John McMurdo and later lived as John Douglas.  
Ответ: Birdy Edwards was a Pinkerton detective working to collect evidence against the Scowrers gang. [2][3]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q40 (context) Who was Colonel Sebastian Moran and what weapon did he use?**  
Эталон: Moriarty's chief of staff, a big-game hunter; he shot with a silent air-gun (The Empty House).  
Ответ: Colonel Sebastian Moran was a former soldier and sharpshooter, known for his expertise in heavy game hunting [4][2]. He used an air-gun with an expanding bullet to shoot Ronald Adair [1].  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q41 (context) What was the Gloria Scott, and why did the message about it kill Justice Trevor?**  
Эталон: A convict ship on which a mutiny happened; Trevor senior was an escaped convict and the coded note meant his past had been exposed.  
Ответ: The Gloria Scott was the name of a ship involved in a case that Sherlock Holmes solved [1][3]. The message about the Gloria Scott killed Justice Trevor because it contained a warning that implied he was involved in a scandal or crime related to the ship, leading to his horror and subsequent death [2].  
Судья: faithfulness=3.0, correctness=3.0 — Partially correct, but the passages do not explicitly state that the message killed Trevor. It implies his death due to the shock, but the exact cause is not clearly stated.  

**q42 (context) What did the two Holmes brothers argue about when they first observed a man from the club window?**  
Эталон: They deduced that a passer-by was an old soldier, a non-commissioned officer recently discharged, who served in India.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q43 (context) Which two stories describe Holmes's apparent death and his return three years later?**  
Эталон: The Final Problem (the struggle at Reichenbach) and The Adventure of the Empty House (his return).  
Ответ: The story that describes Holmes's apparent death and his return three years later is "The Adventure of the Empty House" [2]. This event is not mentioned in "The Return of Sherlock Holmes" stories but is a central plot point in "The Adventure of the Empty House".  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not fully supported by the passages and is incorrect. The passages do not mention that the event is not in 'The Return of Sherlock Holmes' stories, and the reference answer is correct.  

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
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q47 (unanswerable) Which university did Holmes study at, and what was his degree?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: According to the passage [1], Holmes studied at the University of London and took his degree of Doctor of Medicine there. [A Study in Scarlet]  
Судья: faithfulness=5.0, correctness=1.0 — Inaccurate, as the passage only mentions the narrator taking a degree at the University of London, not Holmes.  

**q48 (unanswerable) On what date was Sherlock Holmes born?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is correct.  

**q49 (unanswerable) Who plays Sherlock Holmes in the BBC series Sherlock?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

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
