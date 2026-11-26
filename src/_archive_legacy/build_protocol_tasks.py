# -*- coding: utf-8 -*-
"""TB-0017 Wet-Lab Protocol / Binary: expert-curated tendon protocol validity questions.
Each item is a protocol snippet; answer = Valid (A) or Invalid (B) with a definite scientific reason.
Ground truth is expert-defined (label_source = expert curation), mirroring curated benchmark tasks.
"""
import json, random
import pandas as pd
random.seed(7)
OUT = "/home/user/Doubao/chats/38452692470645506/tendonbench/output"
SYSTEM = "You are a biomedical AI specialized in tendon biology, trained on genomic, transcriptomic, and clinical data."

# (technique, protocol_text, valid:bool, reason)
ITEMS = [
 ("TRIzol RNA extraction","After homogenizing tendon in TRIzol, add chloroform, vortex, centrifuge 12,000g 15 min at 4C, transfer the upper AQUEOUS phase to a new tube, then add isopropanol to precipitate RNA.",True,"Correct: RNA stays in the upper aqueous phase after chloroform separation."),
 ("TRIzol RNA extraction","After chloroform separation in TRIzol, transfer the lower organic (phenol-chloroform) phase and precipitate with isopropanol to obtain total RNA.",False,"Wrong: RNA is in the upper aqueous phase; the lower organic phase contains DNA/protein/lipid."),
 ("TRIzol RNA extraction","Wash the RNA pellet with 75% ethanol prepared in DEPC-treated water, air-dry briefly, and dissolve in RNase-free water.",True,"Correct: 75% ethanol wash removes salts; RNase-free conditions preserve RNA."),
 ("TRIzol RNA extraction","Dissolve the final RNA pellet in standard tap water and store at room temperature for long-term use.",False,"Wrong: tap water contains RNases/ions; RNA needs RNase-free water and -80C storage."),
 ("qPCR relative quantification","Use the 2^(-ddCt) method with a stable reference gene (e.g., GAPDH/ACTB validated for tendon) and technical triplicates.",True,"Correct: validated reference gene + triplicates is standard for relative quantification."),
 ("qPCR relative quantification","Compute relative expression as 2^(-ddCt) using the target gene's own Ct as the reference (no housekeeping gene).",False,"Wrong: ddCt requires an independent stable reference gene, not the target itself."),
 ("qPCR primer design","Design primers spanning an exon-exon junction, amplicon 80-150 bp, and verify a single melt-curve peak.",True,"Correct: junction-spanning primers avoid gDNA; single melt peak indicates specificity."),
 ("qPCR primer design","Use primers with amplicon 1500 bp and accept multiple melt-curve peaks as normal.",False,"Wrong: qPCR amplicons should be short (80-150 bp); multiple melt peaks indicate nonspecific products/primer dimers."),
 ("Immunohistochemistry","For formalin-fixed paraffin tendon sections, perform heat-induced epitope retrieval in citrate buffer pH 6 before primary antibody.",True,"Correct: HIER un masks cross-linked epitopes in FFPE tissue."),
 ("Immunohistochemistry","Skip antigen retrieval on FFPE tendon sections and expect strong nuclear SCX staining with a standard protocol.",False,"Wrong: FFPE cross-linking usually requires antigen retrieval for robust staining."),
 ("Immunofluorescence","Permeabilize cells with 0.1% Triton X-100, block with 5% BSA, incubate primary antibody, then fluorophore-conjugated secondary, and counterstain nuclei with DAPI.",True,"Correct: standard IF workflow for intracellular targets."),
 ("Immunofluorescence","Add DAPI before the primary antibody and image without any permeabilization for an intracellular transcription factor.",False,"Wrong: intracellular TF needs permeabilization; DAPI is a nuclear counterstain typically applied last."),
 ("CCK-8 assay","Seed tendon stem/progenitor cells in 96-well plates, add CCK-8, incubate 1-2 h, and read absorbance at 450 nm.",True,"Correct: CCK-8 formazan is read at 450 nm."),
 ("CCK-8 assay","Read CCK-8 absorbance at 260 nm to quantify viable tendon cells.",False,"Wrong: 260 nm is nucleic-acid absorbance; CCK-8 is read at 450 nm."),
 ("Western blot","Lyse tendon in RIPA with protease inhibitors, quantify by BCA, load equal protein, transfer to PVDF, block 5% milk, probe primary then HRP secondary.",True,"Correct: standard quantitative Western workflow."),
 ("Western blot","Normalize Western band intensity to total loaded volume without any loading control or total-protein stain.",False,"Wrong: normalization requires a loading control (e.g., GAPDH) or total-protein stain."),
 ("Tendon histology (Bonar)","Score Bonar items (tenocyte morphology, ground substance, collagen arrangement, vascularity) each 0-3 by a trained observer on H&E sections.",True,"Correct: Bonar is a 0-3 per-item histopathology score (image-based, not a text-LLM task)."),
 ("Tendon mechanical test","Mount the tendon, measure cross-sectional area, and report failure stress as failure load divided by cross-sectional area.",True,"Correct: stress = load / area; needed to compare specimens."),
 ("Tendon mechanical test","Report failure load (N) alone as 'material strength' and compare tendons of different sizes without normalizing to area.",False,"Wrong: load is structural; material strength requires stress (load/area)."),
 ("Cell culture","Culture tendon-derived cells in DMEM + 10% FBS + 1% penicillin/streptomycin at 37C, 5% CO2.",True,"Correct: standard mammalian cell culture conditions."),
 ("Cell culture","Culture tendon cells at 37C in a sealed incubator with 0% CO2 and expect stable medium pH.",False,"Wrong: bicarbonate-buffered medium needs 5% CO2 to maintain pH."),
 ("RNA quality control","Assess RNA integrity by RIN (Bioanalyzer) and purity by A260/A280 ~2.0 before library prep.",True,"Correct: RIN + A260/A280 are standard RNA QC metrics."),
 ("RNA quality control","Accept RNA with A260/A280 = 1.2 and RIN = 3 for mRNA-seq library preparation as high quality.",False,"Wrong: A260/A280 ~1.2 indicates protein/phenol contamination; RIN 3 is degraded."),
 ("siRNA knockdown","Transfect tendon cells with SCX siRNA using a lipid reagent, include a non-targeting control, and confirm knockdown by qPCR and Western.",True,"Correct: proper controls + dual validation of knockdown."),
 ("siRNA knockdown","Confirm SCX knockdown only by a viability assay (CCK-8) without measuring SCX mRNA or protein.",False,"Wrong: viability does not demonstrate target knockdown."),
 ("Differential expression","For paired lesional/non-lesional tendon samples, use a paired test (or donor as a blocking factor) in the DE model.",True,"Correct: pairing by donor controls inter-individual variation."),
 ("Differential expression","Treat 23 paired tendon samples as 46 independent replicates and run an unpaired t-test ignoring donor.",False,"Wrong: ignoring pairing inflates false positives; donor must be modeled."),
 ("Oligopeptide handling","Dissolve lyophilized oligopeptide in sterile PBS, aliquot, and store at -20C avoiding repeated freeze-thaw.",True,"Correct: aliquoting avoids freeze-thaw degradation."),
 ("Oligopeptide handling","Store reconstituted oligopeptide solution at 4C for months with repeated freeze-thaw cycles and expect full activity.",False,"Wrong: repeated freeze-thaw and long 4C storage degrade peptides."),
 ("Statistics","Report n as the number of independent donors/animals, not the number of technical replicate wells.",True,"Correct: biological replicates define n."),
 ("Statistics","Report n = 96 because a 96-well plate was used, treating each well as an independent biological replicate.",False,"Wrong: wells are technical replicates; n is biological replicates."),
]

def main():
    rows = []
    for i,(tech,text,valid,reason) in enumerate(ITEMS):
        # randomize option order to avoid position bias
        opts = [("Valid",True),("Invalid",False)]
        random.shuffle(opts)
        (labA,vA),(labB,vB) = opts
        ans = "A" if vA==valid else "B"
        user = (f"Technique: {tech}\n\nIs the following protocol step scientifically valid for tendon research? "
                f"Answer with one letter.\n\nOptions: A. {labA}  B. {labB}\n\nProtocol:\n{text}")
        meta = {"source":"expert_curation","technique":tech,"valid":valid,"reason":reason,
                "label_source_category":"expert curation"}
        rows.append({
            "lb_id":"TB-0017","pool":"wetlab_protocol_binary","display_name":"WetLab Protocol / Binary",
            "display_group":"WetLab Protocol","domain":"functional","format":"binary","metric":"accuracy","units":None,
            "messages":[{"role":"system","content":SYSTEM},{"role":"user","content":user},{"role":"assistant","content":ans}],
            "task":"wetlab_protocol_binary","metadata":json.dumps(meta,ensure_ascii=False),
        })
    df = pd.DataFrame(rows)
    df.to_parquet(f"{OUT}/functional_protocol.parquet", index=False)
    print("TB-0017 protocol items:", len(df), "| valid:", sum(x[2] for x in ITEMS), "| invalid:", sum(not x[2] for x in ITEMS))

if __name__ == "__main__":
    main()
