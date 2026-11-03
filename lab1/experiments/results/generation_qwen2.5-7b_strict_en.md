# generation_qwen2.5-7b_strict_en

| Метрика | Значение |
|---|---|
| fact_cov | 0.407 |
| false_refusal | 0.395 |
| refusal_ok | 0.900 |
| cite_precision | 0.481 |
| cited | 1.000 |
| ctx_hit@5 | 0.558 |
| ctx_recall@5 | 0.512 |
| faithfulness | 4.660 |
| correctness | 4.491 |
| latency_s | 7.302 |

## По типам вопросов

| Тип | n | FactCov | Отказы | Correctness |
|---|---|---|---|---|
| factoid | 13 | 0.46 | 6/13 | 4.69 |
| lookup | 12 | 0.46 | 3/12 | 4.08 |
| procedural | 9 | 0.22 | 5/9 | 4.67 |
| context | 9 | 0.44 | 3/9 | 4.44 |
| unanswerable | 10 | nan | 9/10 | 4.60 |

## Ответы

**q01 (factoid) At what address did Holmes and Watson take rooms together?**  
Эталон: At 221B Baker Street (A Study in Scarlet, ch. II).  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly identified the lack of information in the passages.  

**q02 (factoid) Who is always 'the woman' to Sherlock Holmes?**  
Эталон: Irene Adler (A Scandal in Bohemia).  
Ответ: Irene Adler is always 'the woman' to Sherlock Holmes, as mentioned in "A Scandal in Bohemia" [1].  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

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
Ответ: The word written in blood on the wall in A Study in Scarlet was "RACHE" [1][5].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q09 (factoid) What killed Julia Stoner in The Speckled Band?**  
Эталон: A swamp adder, the deadliest snake in India, sent through the ventilator by Dr. Grimesby Roylott.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q10 (factoid) Where was the blue carbuncle found?**  
Эталон: In the crop of a Christmas goose.  
Ответ: The blue carbuncle was found in the banks of the Amoy River in southern China [1].  
Судья: faithfulness=1.0, correctness=1.0 — Incorrect location.  

**q11 (factoid) Who was the ancestor whose wickedness began the curse of the Baskervilles?**  
Эталон: Hugo Baskerville.  
Ответ: [1] The passage mentions that the curse began due to "foul passions whereby our family has suffered so grievously," but does not specify which ancestor's wickedness started the curse. The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is appropriate as the answer is not in the passages.  

**q12 (factoid) What instrument does Sherlock Holmes play?**  
Эталон: The violin.  
Ответ: According to the passage [1] from "A Study in Scarlet," Sherlock Holmes plays the violin. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passages  

**q13 (factoid) Where does Holmes keep his tobacco?**  
Эталон: In the toe end of a Persian slipper (The Musgrave Ritual).  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer as the passages do not contain the information.  

**q14 (lookup) What was hidden inside one of the six busts of Napoleon?**  
Эталон: The famous black pearl of the Borgias.  
Ответ: The Borgia pearl was hidden inside one of the six busts of Napoleon. Specifically, it was placed inside a wet plaster cast in the factory where Beppo worked, and later it was hidden in a bust that he broke to search for it. [1] The Return of Sherlock Holmes › The Adventure of the Six Napoleons  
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
Судья: faithfulness=3.0, correctness=2.0 — Partially correct, but incomplete and confusing.  

**q19 (lookup) What was the curious incident of the dog in the night-time in Silver Blaze?**  
Эталон: The dog did nothing in the night-time — it did not bark, so the intruder was someone it knew.  
Ответ: The curious incident of the dog in the night-time in Silver Blaze was that the dog did nothing, despite someone going to the stables and presumably taking the horse Silver Blaze without making a sound. [2] Silver Blaze: The Memoirs of Sherlock Holmes  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q20 (lookup) Who cut off Victor Hatherley's thumb, and with what?**  
Эталон: Colonel Lysander Stark, with a heavy blade like a cleaver, as Hatherley hung from a window.  
Ответ: Victor Hatherley's thumb was cut off by someone who used a heavy weapon [3]. The specific identity of the attacker is not provided in these passages.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly identifies the attacker and the weapon, though the identity is not specified.  

**q21 (lookup) What is the Latin name of the poison in The Devil's Foot?**  
Эталон: Radix pedis diaboli — the devil's-foot root from West Africa.  
Ответ: The Latin name of the poison in The Devil's Foot is "Radix pedis diaboli" as mentioned in [1] of "The Adventure of the Devil's Foot".  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage  

**q22 (lookup) What killed Fitzroy McPherson in The Lion's Mane?**  
Эталон: A jellyfish, Cyanea capillata (the lion's mane).  
Ответ: The strange reticulated pattern of red, inflamed lines on Fitzroy McPherson's shoulder, which resembled a "Lion's Mane," was the death-mark that killed him. [1][3] The Case-book of Sherlock Holmes › The Adventure of the Lion's Mane  
Судья: faithfulness=3.0, correctness=1.0 — Partially correct, but the jellyfish is not mentioned in the passages.  

**q23 (lookup) How was the hound made to glow in the dark?**  
Эталон: Its muzzle was smeared with a cunning preparation of phosphorus.  
Ответ: The hound was made to glow in the dark due to phosphorus. This is mentioned in [3] where it states, "I placed my hand upon the glowing muzzle, and as I held them up my own fingers smouldered and gleamed in the darkness." [The Hound of the Baskervilles, Chapter 14]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q24 (lookup) Who was Stapleton really?**  
Эталон: A Baskerville — the son of Rodger Baskerville, Sir Charles's younger brother.  
Ответ: Stapleton was actually the half-brother of Sir Charles Baskerville and the mastermind behind the hound and the death of Sir Charles [4][The Hound of the Baskervilles › Chapter 15. A Retrospection]. He had designs on Sir Henry Baskerville and used the hound as a means to scare him away or worse [1][The Hound of the Baskervilles › Chapter 15. A Retrospection].  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is made up.  

**q25 (lookup) Under what name did Holmes pose while catching the German agent Von Bork?**  
Эталон: As Altamont, an Irish-American.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q26 (procedural) How did Holmes deduce that Watson had been in Afghanistan?**  
Эталон: Medical type with a military air → army doctor; dark face but fair wrists → back from the tropics; haggard → hardship and sickness; stiff left arm → wounded; so: Afghanistan.  
Ответ: Holmes deduced that Watson had been in Afghanistan based on his experience of camp life there, as mentioned in "The Boscombe Valley Mystery" [1].  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage.  

**q27 (procedural) How did Holmes find out where Irene Adler hid the photograph?**  
Эталон: He staged a false fire alarm with a smoke-rocket; she rushed to the photograph in a recess behind a sliding panel.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q28 (procedural) How did Holmes begin to decipher the dancing men?**  
Эталон: By frequency: the commonest figure must be E, the most common letter in English.  
Ответ: Holmes began to decipher the dancing men by examining the hieroglyphics left by the drawer. He received several examples, including two different inscriptions, which allowed him to start analyzing the patterns and meanings. [1] The Return of Sherlock Holmes › The Adventure of the Dancing Men  
Судья: faithfulness=3.0, correctness=2.0 — The answer is partially supported by the passages, as it mentions Holmes receiving examples of the dancing men. However, it does not accurately reflect the method Holmes used to begin deciphering, whi  

**q29 (procedural) How did Holmes survive his struggle with Moriarty at the falls?**  
Эталон: He used baritsu (Japanese wrestling) to slip Moriarty's grip; Moriarty fell, Holmes climbed the cliff and hid.  
Ответ: According to the passage [1] from "The Adventure of the Empty House," Holmes survived his struggle with Moriarty by using his knowledge of baritsu, a Japanese system of wrestling. He slipped through Moriarty's grip and managed to push Moriarty off the cliff, where he fell to his death. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passage.  

**q30 (procedural) How did Holmes make his illness convincing in The Dying Detective?**  
Эталон: He fasted for three days (neither food nor drink) and used make-up, to fool Culverton Smith.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly identified lack of information  

**q31 (procedural) How did Dr. Roylott get the snake into his stepdaughter's room?**  
Эталон: Through a ventilator into the next room; the snake climbed down a dummy bell-rope to the bed.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q32 (procedural) How did Holmes trace the stolen carbuncle back to the thief?**  
Эталон: He followed the goose: Henry Baker → the Alpha Inn → the dealer Breckinridge in Covent Garden → Mrs. Oakshott → James Ryder, the hotel attendant.  
Ответ: Holmes traced the stolen carbuncle back to the thief by investigating the sales chain of the geese that contained the carbuncle. He learned that the geese were sold by Mrs. Oakshott to Breckinridge, then to Mr. Windigate, and finally to his club member, Henry Baker. This information, combined with his deduction skills, allowed Holmes to identify the thief [2][The Adventure of the Blue Carbuncle].  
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
Ответ: Holmes seems to find Gregson and Lestrade less than satisfactory. He expresses that they have failed to solve the case and hints that he has more information, stating, "I have just come from his room, I was the first to discover what had occurred." [1] He also directly comments on their methods, saying, "We want something more than mere theory and preaching now, though. It is a case of taking the man." [2] Holmes's attitude suggests he believes their approaches are inadequate. [A Study in Scarlet, Part I, Chapter VII]  
Судья: faithfulness=3.0, correctness=2.0 — Inaccurate and not fully supported.  

**q38 (context) Whom did Watson become engaged to at the end of The Sign of the Four?**  
Эталон: Miss Mary Morstan accepted him as a future husband.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q39 (context) Who was Birdy Edwards in The Valley of Fear?**  
Эталон: A Pinkerton detective who infiltrated the Scowrers as John McMurdo and later lived as John Douglas.  
Ответ: Birdy Edwards was a Pinkerton detective working to gather evidence against the Scowrers gang. [2][3]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q40 (context) Who was Colonel Sebastian Moran and what weapon did he use?**  
Эталон: Moriarty's chief of staff, a big-game hunter; he shot with a silent air-gun (The Empty House).  
Ответ: Colonel Sebastian Moran was a former soldier and sharpshooter, known for his expertise in heavy game hunting [4][2]. He used an air-gun with an expanding bullet to shoot Ronald Adair [1].  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q41 (context) What was the Gloria Scott, and why did the message about it kill Justice Trevor?**  
Эталон: A convict ship on which a mutiny happened; Trevor senior was an escaped convict and the coded note meant his past had been exposed.  
Ответ: The Gloria Scott was the name of a ship involved in a case that Sherlock Holmes investigated [1]. The message about the Gloria Scott killed Justice Trevor because it contained a warning that struck him with horror, leading to his sudden death [2]. The exact nature of the message and its contents that caused Trevor's death are not explicitly stated in the provided passages [1][2][3].  
Судья: faithfulness=3.0, correctness=3.0 — Partially supported, but not fully faithful or correct. The system answer is partially correct in that the message did cause Trevor's death, but it does not accurately reflect the specific content of   

**q42 (context) What did the two Holmes brothers argue about when they first observed a man from the club window?**  
Эталон: They deduced that a passer-by was an old soldier, a non-commissioned officer recently discharged, who served in India.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q43 (context) Which two stories describe Holmes's apparent death and his return three years later?**  
Эталон: The Final Problem (the struggle at Reichenbach) and The Adventure of the Empty House (his return).  
Ответ: The story "The Adventure of the Empty House" describes Holmes's apparent death and his return three years later [2][3].  
Судья: faithfulness=5.0, correctness=5.0 — Correct and fully supported by the passages  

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
Ответ: According to the passage [1], Holmes studied at the University of London and took his degree of Doctor of Medicine there. ["A Study in Scarlet," Part I, Chapter I]  
Судья: faithfulness=5.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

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
