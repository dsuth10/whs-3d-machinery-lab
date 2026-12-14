# Technical review before training use

**Current status** · Independent discussion prototype, 12 December 2026. Human review is outstanding. All 42 items in the register for learning build b8063f1 remain pending. The documentation release b87b7ea leaves the reviewed file hashes unchanged.

| Item | Evidence available | Review needed |
| --- | --- | --- |
| Generic forklift | [Calibration reference](tests/input/notes.md), [reverse views](tests/review/notes.md) and [hybrid](tests/hybrid/notes.md) | Confirm actual equipment and configuration before writing model-specific instructions. |
| 8FG25 | [Sources](tests/toyota/references.md), [measurements](tests/toyota/model/notes.md), [reconstruction](tests/toyota/trellis/notes.md) | Check exact variant, manual revision, mast, tyre type, attachments, controls, restraints and decals. The three matched dimensions cannot validate these details. |
| KX080-4 | [Dossier](best-documented-digger-3d-whs-dossier.md), [base manual](https://cdn.bfldr.com/JXWPO0W5/as/jh2g9vvnrqm4vr43zg9h54/KX080-4-Operator-Manual-English#page=125), [trial](tests/kubota/trial/notes.md) | Confirm region, attachment, arm and manual applicability. Check HS-01 to HS-18 separately from printed page 3’s component numbers. |
| Activities | [Queensland forklift guidance](https://www.worksafe.qld.gov.au/__data/assets/pdf_file/0015/17142/forklift-safety-workers.pdf#page=2), [traffic management](https://www.worksafe.qld.gov.au/news-and-events/alerts/incident-alerts/2026/worker-sustains-crush-injuries-from-falling-pipe) | Check each prompt and response against site procedures and the applicable manual. Validate sightlines and clearances separately. |
| Learning evidence | Temporary public feedback and simulated host reporting | Test keyboard, screen reader, real touch devices, language and alternative access. Agree on criteria and data handling before recording results. |

See [the extended motion study](tests/kubota/motion/notes.md), [private review register](Review-records/review-20261212-221835.csv) and [pilot checklist](PILOT.md). The forklift editor creates new drafts. Recheck each changed prompt, example, asset and camera view before accepting an export.

## Record each review

Retain the release commit, asset hash, reviewer role, date, reference edition and page, finding, decision and required correction. Record acceptance for a specified use or return the item for changes. Retest affected modes after corrections. Keep reviewer details and participant records outside the public export.
