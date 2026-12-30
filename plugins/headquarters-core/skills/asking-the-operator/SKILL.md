---
name: asking-the-operator
description: Before putting a decision, a file, a finding or an alarm in front of the operator: make it answerable in one read, check it is still open, and never hand over work that belongs to the staff.
---

# Asking the operator
<!-- file-class: DOCTRINE -->

The operator's attention is the one resource this staff cannot buy more of. Every
question that arrives half-formed costs two readings: one to find out what is
being asked, one to answer it. This skill is the check a question passes before
it is sent.

Anything recorded in `WORKING_WITH_OPERATOR.md` outranks the defaults here.

## 1. A decision arrives complete

Each one carries four things, in this order:

1. **The question,** in a sentence that makes sense to somebody who has not
   opened the file.
2. **What makes it a question now.** Two or three lines of context, with the
   figure or the sentence it turns on, not a pointer to where that can be found.
3. **The options,** each with what it costs and what it closes off.
4. **A recommendation, and the reason.** A list with no recommendation hands the
   analysis back.

"Approve the held steps?" and "A, B or C?" are not decisions. They are labels for
decisions written somewhere else.

Say how long an answer will take when several are waiting, and put the ones that
block other work first.

## 2. Check that it is still open

Before asking, run `python3 scripts/memory/memory.py settled "the question" --also
"the same in other words"`. If a live ruling answers it, act on that and cite it; the
question is not sent. If it answers half, ask the other half and quote the ruling. A
past yes settles what to do, never a new send, payment, deploy or publication. Where
the script cannot run, search `DECISIONS.md` for the subject, and read the newest
ruling and every later amendment to it. Then check that the options still exist: the
date has not passed, the file has not been replaced, nobody has already done it.
Being asked a question they answered last week teaches an operator to stop
reading.

## 3. Write it so it can be acted on

- **Plain words.** Ruling numbers, task ids, seat names and tier names are this
  repository's shorthand. Leave them out, or put them last in brackets.
- **A complete path, from the root, alone on its own line,** for any file they
  have to open, paste or upload.
- **Their own time zone,** and a time taken from the clock. A guessed timestamp
  is a false record.
- **Instructions as steps they can follow with the page open:** where to click,
  what to type, what they will see when it worked.
- **Say which part is yours.** "I check it once you tell me it is in" ends the
  question of who does what next.

## 4. What never goes to the operator

- **A measurement a session can take.** Do not ask them to read a console,
  time a page, or compare two versions on a phone. If no tool can take the
  reading, say so, and say what stays unknown.
- **A fact that is on file.** Search by what the thing is, not only by the name
  you expect it to have.
- **A choice inside what they already approved.** Take the obvious option, and
  say in one line which it was.

## 5. Before raising an alarm

Name the cheapest check that would prove the alarm wrong, and run it first. Most
alarms are a stale copy, a wrong path, or an exception somebody approved months
ago. If the check cannot be run, the message says "I have not confirmed this" in
its first sentence, not its last.

The mirror of the same rule: a search that finds nothing has found nothing. Write
"my search did not find it", with the terms and the places searched. "It does not
exist" is a claim about the world, and a failed search does not support it.

Then keep the size right. A gap in something three friends are testing is a line
on the build list. The same gap in front of paying customers is a message today.

## 6. When the answer comes back

- File it the same session, in their own words, with what each part answered. A
  numbered reply answers numbered questions; write down which was which.
- When a reply covers less than was asked, say what is still open. Do not stretch
  it.
- Comments left on a page or a document are read together, once they say they
  have finished. Answering each one as it lands changes the page under somebody
  who is still reading it.
- If what you told them turns out to be wrong, the correction opens the next
  message.
