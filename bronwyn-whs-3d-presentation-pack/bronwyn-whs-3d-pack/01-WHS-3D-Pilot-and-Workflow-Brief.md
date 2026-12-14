# 3D WHS pilot and workflow brief

*A draft for the one-hour discussion with Bronwyn Fletcher (Queensland Government OIC) on media options for L&D instructional design: a small, measurable workplace health and safety pilot that uses a local AI workflow to build interactive 3D models with hazard hotspots.*

Live page: [3D WHS pilot and workflow brief](https://cursor.com/canvas/store-8671e20f-8960-4349-acc2-00488308aeae/ccce85d2-2524-487a-9df9-eda628916713)

## Context and meeting goal

| | |
| --- | --- |
| **Meeting** | Media options for L&D Instructional design, one hour |
| **With** | Bronwyn Fletcher, Queensland Government OIC |
| **Format** | Informal discussion of ideas, not a formal presentation |
| **Status** | Draft for Douglas to review before the meeting |

The idea to put forward is moving beyond simply presenting information on screen, towards learning where people actively engage with the material, make decisions, receive feedback and apply what they learn. The practical way in is one small, measurable workplace health and safety (WHS) pilot, rather than a large upfront investment in 3D artists or game developers.

## The automated 3D WHS workflow

High-quality 3D training usually stalls on two costs: paying a 3D artist to build each model, and finding someone who knows a game engine such as Unity to build the interactive logic. This three-step workflow aims to reduce both, using local tools and web delivery.

| Step | What happens | Output |
| --- | --- | --- |
| **1. Specs to WHS data** | An AI agent is given the exact specifications and safety manual for one machine, such as a specific forklift make and model, and extracts its components, hazard zones and callout text. | A structured list: part, make and model, hazard, safe control |
| **2. Local 3D asset creation** | TRELLIS.2, run through `ComfyUI-Trellis2` (MIT-licensed, local on Windows), turns reference views into a textured 3D model, and handles thin or open structures such as masts, forks and overhead guards well. Real manufacturer photos are used as reference views where available. Hunyuan3D 2.1 and Hunyuan3D-2mv are fallbacks for machines with less graphics memory. | A textured PBR `GLB` model, the standard file for 3D on the web |
| **3. Web and VR delivery with hotspots** | The model goes into Pano2VR 8.1, which fits a Garden Gnome setup and exports for the web (HTML5) and Meta Quest, or into a lightweight browser viewer embedded in Articulate Storyline or Rise. | An interactive model learners can rotate, with clickable named parts and hazard hotspots |

> **Blender pass and accuracy check.** Models generated from images can get mechanical detail wrong. A quick Blender pass of about 5 minutes separates and names the key parts (`mast`, `forks`, `overhead_guard`, `counterweight`, `wheels`) so Pano2VR 8.1 or a web viewer can attach hotspots to them, and checks safety-critical clearances and blind spots before the model is used for training. Hotspot text drawn from manuals should also be checked against the manufacturer's documents and current WHS guidance.

Neither Pano2VR nor a simple browser viewer includes quizzes or learning-record (SCORM) tracking on its own. Scoring would sit in Storyline or Rise around the embedded activity, so results can still be recorded in the learning management system. Callouts can be kept as editable text, so the L&D team can update hazards and scenarios without a Unity developer.

## Proposed pilot: forklift pre-start and hazard identification

Take one existing WHS topic, for example the pre-start inspection and hazard identification for a specific forklift make and model, and redesign it.

1. **Short video.** A brief introduction to the machine and what the pre-start check covers.
2. **Interactive 3D model.** Learners rotate the forklift and click hazard hotspots to see the part, the risk and the safe control.
3. **Decision and scenario check.** A short scenario asks learners to spot defects or hazards and decide what to do, with immediate feedback.

Offer flexible pathways for different levels of experience and confidence: a guided version for newer staff, and optional deeper detail for experienced operators, with everyone meeting the same essential outcomes.

- Learner engagement, compared with the existing delivery
- Hazard-identification accuracy on the scenario check
- Completion and self-reported confidence

Compare these before committing to a broader rollout, so any decision to expand rests on evidence from the pilot.

## Talking points and opening question

> "Are there particular training areas where you're finding that traditional delivery methods aren't achieving the engagement or outcomes you'd like?"
>
> *Suggested opening question for Bronwyn*

1. **Agree the pilot topic and brief.** Choose one WHS topic and the make and model, and settle the measures of success.
2. **Stand up the local ComfyUI 3D workflow.** Install TRELLIS.2 via `ComfyUI-Trellis2` on a local Windows machine and test it on the chosen machine's photos, specifications and manual.
3. **Deliver a working interactive 3D forklift WHS demo.** A model with hazard hotspots, running in the browser and viewable in VR, ready to show alongside the existing training.
