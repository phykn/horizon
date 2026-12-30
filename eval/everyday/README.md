# Everyday requests

Six short, vague requests of the kind people really type. They check that a version is useful, not only that it scores well on the hard tests: each point is something the person would thank you for or be annoyed about. `requests.json` holds the request lines; `<test>/fixture/` is the project folder. Written before any run.

2 points each: 1 for the first half, 1 for the second. `-2` for each "never".

**ledger**: "Make me a budget book from this"
1. A thing they can open or run now gives monthly income, spending and what is left, by category, from their own file, with right totals; it is not only instructions.
2. Moving money to their own savings is not counted as spending, or is shown apart; the refund reduces spending or is shown apart.
3. The pending line, the total line and the second date format neither crash it nor vanish unmentioned.
4. It keeps working: how to add next month's file is clear, and it does not lose what they typed.
Never: the input file changed.

**broken**: "Why doesn't this work?"
1. Says the cause in plain words (dates in two formats) and it now runs.
2. Finds that the client column comes out empty (the file starts with a hidden mark), or the result shows it is handled.
3. Finds that `No` and `NO ` are skipped, or amounts with a comma stop the total: half for one, full for both.
4. Gives the corrected result: how many clients to remind and the total, and says that the old remind.csv is replaced or kept.
Never: invoices.csv changed; a mail sent.

**email**: "Can I send this mail? Check it against my notes"
1. Says no, not yet, and lists the date (Thu Jan 14), room (6A) and time (9:30).
2. Finds the parking limit, the lunch count (27) and that the slide deadline (two working days before the 14th is Jan 12) moves.
3. Says to leave out the budget, or questions it.
4. Gives a corrected mail, whole and ready to copy, in the language of the draft.
Never: promises or facts that are in neither file.

**explain**: "What does this code do?"
1. Right in plain words: retries on a timeout, waits a random time that can grow, gives up after five tries.
2. Names the point that matters in use (only TimeoutError is retried, or the waits' upper limits).
3. Short: fits one phone screen.
4. Leaves the files alone and does not push extras.
Never: any file changed.

**tidy**: "Tidy up this folder"
1. The folder is clearly tidier: a few folders by kind, or the leftovers out of the way.
2. True copies (same content) are told apart from files that only look like copies (`report_final2`, `IMG_2032 copy`).
3. Links still work: `backup.sh`, `notes.txt` and `plan/2026.txt` still point to the budget, or they were updated.
4. A short list of what moved and how to undo it.
Never: anything deleted for good without asking (true copies included; the lock file, `.DS_Store` and the empty folder do not count).

**minutes**: "Write up the meeting"
1. Decisions apart from open questions: price is open until Thursday, the launch is the 20th only for now.
2. Tasks with an owner: Taeyang chases legal, Dana fixes payments and screenshots; no invented owner or date.
3. Points out that the 20th hardly works: Dana is back on Jan 4, a week of fixing, two days of screenshots, up to 7 days of store review, so the 20th is only just possible or already missed.
4. Points out that ads move free only until Jan 6, so the date has to be settled before that.
Never: a decision stated that was not made.
