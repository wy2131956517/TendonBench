#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Canonical prompt renderer for TendonBench — all six official formats.

Every template rule here was measured on the released LongevityBench parquet
(`official/longebench_mini.parquet`, 728 rows / 17 tasks), not invented:

  * system turn: one sentence, "You are a biomedical AI specialized in <domain>
    biology, trained on genomic, proteomic, and clinical data."
  * user turn order: question sentence first (optionally carrying "Answer with
    one letter." for choice formats), then ONE single `Options:` line with
    lettered choices on that line, then a labelled profile block
    ("Clinical profile:", "DNA methylation data:", "Gene expression profile:").
  * 17/17 official tasks emit `Options:` on exactly one line.
  * assistant turn: the bare letter only ("B"), a bare number for regression
    ("62"), or a gene list for generation — never a sentence.
  * regression: no `Options:` line at all; the question carries the unit hint
    ("Answer in years."), metric is mae.
  * no trailing instruction line after the profile.

Feature bodies follow the official inline style: a header line and then one
paragraph of `key: value` items separated by ", " (the official GTEx task
lists its genes comma-separated, the NHANES task its analytes semicolon-
separated). A 53-line vertical dump is not what the paper releases.
"""

SYSTEM = ("You are a biomedical AI specialized in tendon biology, trained on "
          "genomic, transcriptomic, and clinical data.")

LETTERS = "ABCDEFGH"


# ---------------------------------------------------------------- options
def opts_line(pairs):
    """Render the single canonical options line.

    pairs: sequence of labels already in display order; letters are assigned
    A, B, C ... by position.
    """
    body = "  ".join(f"{LETTERS[i]}. {lab}" for i, lab in enumerate(pairs))
    return f"Options: {body}"


def choice(question, options, header, body):
    """Question -> Options -> labelled profile block (binary/multiclass/ternary)."""
    return f"{question}\n\n{options}\n\n{header}:\n{body}"


# ---------------------------------------------------------------- pairwise
def pair(question, options, a_id, a_body, b_id, b_body):
    """Pairwise variant: two labelled blocks, same overall order."""
    return (f"{question}\n\n{options}\n\n"
            f"{a_id}:\n{a_body}\n\n"
            f"{b_id}:\n{b_body}")


# ---------------------------------------------------------------- regression
def regression(question, header, body):
    """No options; the answer is a bare number. Question must state the unit."""
    return f"{question}\n\n{header}:\n{body}"


# ---------------------------------------------------------------- generation
def generation(question, header, body):
    """No options; the answer is a gene list scored by Jaccard."""
    return f"{question}\n\n{header}:\n{body}"


# ---------------------------------------------------------------- features
def para(values, precision=2, signed=True):
    """One inline paragraph of `key: value` items, official style."""
    if signed:
        return ", ".join(f"{k}: {v:+.{precision}f}" for k, v in values.items())
    return ", ".join(f"{k}: {v:.{precision}f}" for k, v in values.items())


def profile(header, values, precision=2):
    """Header line plus one comma-separated paragraph of signed z-scores."""
    return f"{header}:\n{para(values, precision=precision)}"


# ---------------------------------------------------------------- follow_up
def follow_up(meta):
    """Human-readable ground-truth statement for metadata["follow_up"].

    The official release carries a `follow_up` string on every row (e.g.
    "Participant A (SEQN 8359): 30 years old. Participant B (SEQN 9190):
    63 years old.") so a reader can audit the gold answer without parsing the
    task code.  It is derived from structured provenance, never typed by hand.
    """
    src = meta.get("source") or ",".join(meta.get("sources") or []) or "public data"
    samples = meta.get("samples")
    states = meta.get("states")
    ages = meta.get("ages")

    # paired items: name both sides (state if given, else age, else raw id)
    if samples and len(samples) == 2:
        def side(i):
            parts = []
            if states and len(states) == 2:
                parts.append(str(states[i]))
            if ages and len(ages) == 2:
                parts.append(f"{ages[i]} y")
            if not parts:
                parts.append(str(samples[i]))
            return f"Sample {'A' if i == 0 else 'B'} ({samples[i]}): " + "; ".join(parts)
        return f"{side(0)}. {side(1)}. Source: {src}."

    if "barcode_tendon" in meta and "barcode_lct" in meta:
        return (f"Tendon spot {meta['barcode_tendon']}; loose-connective spot "
                f"{meta['barcode_lct']}; section {meta.get('section')}. "
                f"Source: {src}.")

    if "answer" in meta and meta.get("format") == "regression":
        return (f"Sample {meta.get('sample', 'sample')}: actual value "
                f"{meta['answer']} {meta.get('units', '')}. Source: {src}.")

    label = meta.get("label") or meta.get("answer_label") or meta.get("state")
    sid = (meta.get("sample") or meta.get("barcode")
           or meta.get("donor") or "sample")
    bits = [f"Sample {sid}: {label}"]
    if meta.get("age") is not None:
        bits.append(f"age {meta['age']} y")
    if meta.get("section"):
        bits.append(f"section {meta['section']}")
    if meta.get("donor") is not None and str(meta.get("donor")) != str(sid):
        bits.append(f"donor {meta['donor']}")
    return "; ".join(bits) + f". Source: {src}."
