# Deliver the forklift activities

Use a test course and dummy enrolment. Use [the generic SCORM package](forklift/SCORM-1.2.zip) or [the 8FG25 SCORM package](toyota/SCORM-1.2.zip). The custom folder contains a test export until you generate a replacement. The two machine folders contain independent practice activities. The public pages and ordinary offline files do not send scores.

## Verification status

The generic, 8FG25 and custom test exports passed same-origin mock checks for Storyline variables, SCORM completion, score, exit and rejected commits. The three embed examples loaded in an ordinary browser iframe. Actual Articulate and LMS results remain unverified. Record them against the [pilot checklist](../PILOT.md).

## SCORM 1.2

Upload the chosen machine’s `SCORM-1.2.zip` as a SCORM 1.2 activity without unpacking it. Complete all three decisions and choose Finish. Confirm that two correct answers report 67 out of 100 and **completed**. This indicates participation only. No pass threshold has been set. The latest finished attempt replaces the previous score during the session. Exit and confirm persistence, then test an interrupted attempt and a retry. Partial progress is not saved.

See the [SCORM runtime reference](https://scorm.com/scorm-explained/technical-scorm/run-time/run-time-reference/). Simulated tests cover start, scoring, completion, commit failure and finish. Verify the site's actual LMS separately.

## Storyline 360

Create a number variable `WHSScore` initially 0 and a true/false variable `WHSComplete` initially false. Use Insert → Web Object and select the extracted `Storyline` folder containing `index.html`. Display the object in the slide. Add a trigger when WHSComplete changes to true to show a results layer containing `%WHSScore%` and a course completion trigger if appropriate. Publish for testing. The web object looks for GetPlayer in a same-origin parent and sets those variables on Finish. The host course controls LMS reporting. For direct score reporting use the separate SCORM ZIP.

Check [Articulate’s web object instructions](https://www.articulatesupport.com/article/Storyline-360-Adding-Web-Objects). Verify variable changes on a published course, including repeat visits and the site's mobile player.

## Rise 360

Use the matching line of [Rise-embed.txt](Rise-embed.txt) in a multimedia embed block. Provide the public URL as a link if embedding is blocked. Check the published course at narrow widths. For tracking, add a native Rise question or test a tracked Storyline block. A plain iframe does not send marks to Rise. See [Articulate’s embed notes](https://www.articulatesupport.com/article/Rise-How-to-Fix-Invalid-Embed-Code).

## Rebuild

From the consulting workspace run `python offline_lesson.py forklift`, `python offline_lesson.py toyota`, `python courses.py` and `python tests/course_qa.py`. To package a trusted editor export, supply its path to `python courses.py "path/to/index.html"`. This replaces the local custom build. Retain the source independently. Keep course files and reviewer records local until the content and learning design have been accepted.
