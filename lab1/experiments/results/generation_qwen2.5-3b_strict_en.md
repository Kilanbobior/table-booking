# generation_qwen2.5-3b_strict_en

| Метрика | Значение |
|---|---|
| fact_cov | 0.326 |
| false_refusal | 0.302 |
| refusal_ok | 0.900 |
| cite_precision | 0.417 |
| cited | 1.000 |
| ctx_hit@5 | 0.558 |
| ctx_recall@5 | 0.512 |
| faithfulness | 4.170 |
| correctness | 4.170 |
| latency_s | 20.508 |

## По типам вопросов

| Тип | n | FactCov | Отказы | Correctness |
|---|---|---|---|---|
| factoid | 13 | 0.62 | 2/13 | 4.08 |
| lookup | 12 | 0.25 | 3/12 | 4.00 |
| procedural | 9 | 0.06 | 4/9 | 3.67 |
| context | 9 | 0.28 | 4/9 | 4.11 |
| unanswerable | 10 | nan | 9/10 | 5.00 |

## Ответы

**q01 (factoid) At what address did Holmes and Watson take rooms together?**  
Эталон: At 221B Baker Street (A Study in Scarlet, ch. II).  
Ответ: [1] Holmes and Watson took rooms at the Crown Inn.  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q02 (factoid) Who is always 'the woman' to Sherlock Holmes?**  
Эталон: Irene Adler (A Scandal in Bohemia).  
Ответ: [1] Sherlock Holmes always considers Irene Adler as 'the woman'.  
Судья: faithfulness=5.0, correctness=5.0 — Fully supported and correct.  

**q03 (factoid) What is the name of Sherlock Holmes's landlady?**  
Эталон: Mrs. Hudson.  
Ответ: The name of Sherlock Holmes's landlady is Mrs. Hudson. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Both the reference and the system answer are correct and fully supported by the passages.  

**q04 (factoid) How much older than Sherlock is his brother Mycroft?**  
Эталон: Seven years (The Greek Interpreter).  
Ответ: [1] Mycroft Holmes is seven years older than Sherlock. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Fully supported and correct.  

**q05 (factoid) Which club does Mycroft Holmes frequent?**  
Эталон: The Diogenes Club.  
Ответ: [1] [4] Mycroft Holmes frequents the Diogenes Club.  
Судья: faithfulness=5.0, correctness=5.0 — Both the passages and the reference support this answer.  

**q06 (factoid) Who does Holmes call 'the Napoleon of crime'?**  
Эталон: Professor Moriarty (The Final Problem).  
Ответ: [1] Sherlock Holmes calls 'the Napoleon of crime'.  
Судья: faithfulness=1.0, correctness=1.0 — Incorrectly formatted and does not provide the name of the person called 'the Napoleon of crime'.  

**q07 (factoid) At which waterfall did Holmes and Moriarty have their final struggle?**  
Эталон: The Reichenbach Falls in Switzerland.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q08 (factoid) What word was written in blood on the wall in A Study in Scarlet?**  
Эталон: RACHE (German for 'revenge').  
Ответ: [RACHE] [1]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q09 (factoid) What killed Julia Stoner in The Speckled Band?**  
Эталон: A swamp adder, the deadliest snake in India, sent through the ventilator by Dr. Grimesby Roylott.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q10 (factoid) Where was the blue carbuncle found?**  
Эталон: In the crop of a Christmas goose.  
Ответ: [1] The blue carbuncle was found in the banks of the Amoy River in southern China.  
Судья: faithfulness=1.0, correctness=1.0 — Answer is not supported by the passages.  

**q11 (factoid) Who was the ancestor whose wickedness began the curse of the Baskervilles?**  
Эталон: Hugo Baskerville.  
Ответ: [1] The ancestor whose wickedness began the curse of the Baskervilles was Hugo Baskerville.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported  

**q12 (factoid) What instrument does Sherlock Holmes play?**  
Эталон: The violin.  
Ответ: [1] Sherlock Holmes plays the violin. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Both the passages and the reference support the answer.  

**q13 (factoid) Where does Holmes keep his tobacco?**  
Эталон: In the toe end of a Persian slipper (The Musgrave Ritual).  
Ответ: [3] Holmes keeps his tobacco in the toe end of a Persian slipper. [3]  
Судья: faithfulness=5.0, correctness=5.0 — Both statements are fully supported by the passages and correct.  

**q14 (lookup) What was hidden inside one of the six busts of Napoleon?**  
Эталон: The famous black pearl of the Borgias.  
Ответ: The pearl was hidden inside one of the six busts of Napoleon. [3]  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q15 (lookup) What job was Jabez Wilson given by the Red-Headed League?**  
Эталон: To copy out the Encyclopædia Britannica in an office, so he would be away from his shop.  
Ответ: [2] Jabez Wilson was given a job in the Red-Headed League. [2]  
Судья: faithfulness=1.0, correctness=1.0 — Not fully supported, wrong answer  

**q16 (lookup) What were the criminals in The Red-Headed League really after?**  
Эталон: They were tunnelling from Wilson's pawnshop into the vault of the City and Suburban Bank to steal French gold.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q17 (lookup) Who used the dancing men code to send messages to Elsie Cubitt?**  
Эталон: Abe Slaney, a Chicago gangster and her former fiancé.  
Ответ: [2] The person who used the dancing men code to send messages to Elsie Cubitt was not explicitly stated in the given passages. The passages describe Holmes deciphering the messages, but do not specify who sent them. [2]  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q18 (lookup) What treasure was found by following the Musgrave Ritual?**  
Эталон: The ancient crown of the kings of England (of Charles I).  
Ответ: [3] The treasure found by following the Musgrave Ritual was the crown, which is mentioned to be down at Hurlstone.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q19 (lookup) What was the curious incident of the dog in the night-time in Silver Blaze?**  
Эталон: The dog did nothing in the night-time — it did not bark, so the intruder was someone it knew.  
Ответ: [1] The curious incident of the dog in the night-time was that the dog did not bark.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q20 (lookup) Who cut off Victor Hatherley's thumb, and with what?**  
Эталон: Colonel Lysander Stark, with a heavy blade like a cleaver, as Hatherley hung from a window.  
Ответ: [3] Victor Hatherley cut off his own thumb with a heavy weapon. [3]  
Судья: faithfulness=1.0, correctness=1.0 — Inaccurate and unsupported by passages.  

**q21 (lookup) What is the Latin name of the poison in The Devil's Foot?**  
Эталон: Radix pedis diaboli — the devil's-foot root from West Africa.  
Ответ: The Latin name of the poison in The Devil's Foot is Radix pedis diaboli [1].  
Судья: faithfulness=5.0, correctness=5.0 — accurate and fully supported  

**q22 (lookup) What killed Fitzroy McPherson in The Lion's Mane?**  
Эталон: A jellyfish, Cyanea capillata (the lion's mane).  
Ответ: The provided passages do not contain the answer to this question. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q23 (lookup) How was the hound made to glow in the dark?**  
Эталон: Its muzzle was smeared with a cunning preparation of phosphorus.  
Ответ: [3] The hound appeared to be glowing due to phosphorus. [3]  
Судья: faithfulness=5.0, correctness=5.0 — Both answers are fully supported by the passages and correct.  

**q24 (lookup) Who was Stapleton really?**  
Эталон: A Baskerville — the son of Rodger Baskerville, Sir Charles's younger brother.  
Ответ: [1] Stapleton was really a confidant of Stapleton, who had designs upon the old man and the existence of the hound. He had a strong suspicion against Stapleton, and both women, Mrs. Stapleton and Mrs. Lyons, were under his influence. [1]  
Судья: faithfulness=1.0, correctness=1.0 — Made-up information  

**q25 (lookup) Under what name did Holmes pose while catching the German agent Von Bork?**  
Эталон: As Altamont, an Irish-American.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q26 (procedural) How did Holmes deduce that Watson had been in Afghanistan?**  
Эталон: Medical type with a military air → army doctor; dark face but fair wrists → back from the tropics; haggard → hardship and sickness; stiff left arm → wounded; so: Afghanistan.  
Ответ: [1] [1] Holmes deduced that Watson had been in Afghanistan by observing that Watson had a haggard face, which indicated hardship and sickness, and a left arm held in a stiff and unnatural manner, suggesting an injury sustained in the tropics, where an English army doctor would have encountered such conditions.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q27 (procedural) How did Holmes find out where Irene Adler hid the photograph?**  
Эталон: He staged a false fire alarm with a smoke-rocket; she rushed to the photograph in a recess behind a sliding panel.  
Ответ: [1] Holmes found out where Irene Adler hid the photograph by tearing open a letter and discovering a photograph inside, along with a note to Holmes. [1]  
Судья: faithfulness=1.0, correctness=1.0 — Neither the passages nor the reference mention Holmes staging a false fire alarm or using a smoke-rocket. The answer is made up.  

**q28 (procedural) How did Holmes begin to decipher the dancing men?**  
Эталон: By frequency: the commonest figure must be E, the most common letter in English.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q29 (procedural) How did Holmes survive his struggle with Moriarty at the falls?**  
Эталон: He used baritsu (Japanese wrestling) to slip Moriarty's grip; Moriarty fell, Holmes climbed the cliff and hid.  
Ответ: The provided passages do not contain the answer to this question. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q30 (procedural) How did Holmes make his illness convincing in The Dying Detective?**  
Эталон: He fasted for three days (neither food nor drink) and used make-up, to fool Culverton Smith.  
Ответ: [1] Holmes made his illness convincing by noticing and studying Victor's condition closely, suggesting a rare and unexpected disease, and showing concern and empathy towards Victor's situation. [1]  
Судья: faithfulness=1.0, correctness=1.0 — Neither the passages nor the reference mention Holmes fasting or using make-up. The answer is not supported by the passages and does not match the reference.  

**q31 (procedural) How did Dr. Roylott get the snake into his stepdaughter's room?**  
Эталон: Through a ventilator into the next room; the snake climbed down a dummy bell-rope to the bed.  
Ответ: The provided passages do not contain the answer to this question. [1]  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q32 (procedural) How did Holmes trace the stolen carbuncle back to the thief?**  
Эталон: He followed the goose: Henry Baker → the Alpha Inn → the dealer Breckinridge in Covent Garden → Mrs. Oakshott → James Ryder, the hotel attendant.  
Ответ: [2] Holmes traced the stolen carbuncle back to the thief by overhearing the questions the little fellow put to the salesman and providing him with the information needed to trace the geese, which contained the stolen carbuncle. [2]  
Судья: faithfulness=5.0, correctness=5.0 — Both parts of the answer are correctly extracted from the passages and match the reference.  

**q33 (procedural) How did Holmes force Jonas Oldacre out of hiding in The Norwood Builder?**  
Эталон: He set straw smoking in the corridor and had everyone shout 'Fire!', so Oldacre rushed out of his hidden room.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

**q34 (procedural) How did Neville St. Clair earn his money in The Man with the Twisted Lip?**  
Эталон: By begging in the City disguised as the crippled beggar Hugh Boone.  
Ответ: [1] Neville St. Clair earned his money through his occupation with several companies.  
Судья: faithfulness=1.0, correctness=1.0 — The answer is not supported by the passages and is incorrect.  

**q35 (context) Where were Holmes and Watson first introduced?**  
Эталон: In the chemical laboratory at the hospital (Bart's), introduced by young Stamford.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to answer  

**q36 (context) What principle does Holmes state about eliminating the impossible?**  
Эталон: When you have eliminated the impossible, whatever remains, however improbable, must be the truth.  
Ответ: [1] Sherlock Holmes states the principle "when you have eliminated the impossible, then whatever remains, however improbable, must be the truth." [1]  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q37 (context) What is Holmes's opinion of Gregson and Lestrade?**  
Эталон: They are the pick of a bad lot — the best of Scotland Yard, quick and energetic but conventional.  
Ответ: [1] Holmes's opinion of Gregson and Lestrade is that they are surprised and somewhat disappointed by the intelligence they have received. [1]  
Судья: faithfulness=1.0, correctness=1.0 — Made up  

**q38 (context) Whom did Watson become engaged to at the end of The Sign of the Four?**  
Эталон: Miss Mary Morstan accepted him as a future husband.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly refused to provide an answer.  

**q39 (context) Who was Birdy Edwards in The Valley of Fear?**  
Эталон: A Pinkerton detective who infiltrated the Scowrers as John McMurdo and later lived as John Douglas.  
Ответ: [1] [5] Birdy Edwards was a Pinkerton detective who was chosen to break up the gang in the Valley of Fear. He pretended to be a fugitive to gather evidence against them.  
Судья: faithfulness=5.0, correctness=5.0 — Accurate and fully supported by the passages  

**q40 (context) Who was Colonel Sebastian Moran and what weapon did he use?**  
Эталон: Moriarty's chief of staff, a big-game hunter; he shot with a silent air-gun (The Empty House).  
Ответ: [1] Colonel Sebastian Moran was a former British Army officer, specifically from the 1st Bangalore Pioneers. [1] He used an air-gun with an expanding bullet to shoot Ronald Adair through the window of No. 427, Park Lane.  
Судья: faithfulness=5.0, correctness=5.0 — Both the identity and the weapon are correctly supported by the passages.  

**q41 (context) What was the Gloria Scott, and why did the message about it kill Justice Trevor?**  
Эталон: A convict ship on which a mutiny happened; Trevor senior was an escaped convict and the coded note meant his past had been exposed.  
Ответ: The Gloria Scott was a shooting lodge. [2] The message about it killed Justice Trevor because it contained a warning that Hudson had told all, implying that Trevor was implicated in a scandal related to poaching. [2]  
Судья: faithfulness=1.0, correctness=1.0 — Incorrect details and made up.  

**q42 (context) What did the two Holmes brothers argue about when they first observed a man from the club window?**  
Эталон: They deduced that a passer-by was an old soldier, a non-commissioned officer recently discharged, who served in India.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Correct refusal  

**q43 (context) Which two stories describe Holmes's apparent death and his return three years later?**  
Эталон: The Final Problem (the struggle at Reichenbach) and The Adventure of the Empty House (his return).  
Ответ: [1] [2] The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal  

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
Ответ: [1] Sherlock Holmes studied at the University of London and took his degree of Doctor of Medicine.  
Судья: faithfulness=5.0, correctness=5.0 — Correctly identifies the university and degree from the passage.  

**q48 (unanswerable) On what date was Sherlock Holmes born?**  
Эталон: The books do not contain this — the system must refuse.  
Ответ: The provided passages do not contain the answer to this question.  
Судья: faithfulness=5.0, correctness=5.0 — Refusal is correct.  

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
