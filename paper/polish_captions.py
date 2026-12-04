from docx import Document
from pathlib import Path
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx")
d=Document(p)
fix={
"Figure 7. Rejectionsensitivitycarbon.":"Figure 7. Rejection penalty sensitivity: modeled carbon.",
"Figure 8. Rejectionsensitivitycompletion.":"Figure 8. Rejection penalty sensitivity: workload completion.",
"Figure 9. Rejectionsensitivitydeferrals.":"Figure 9. Rejection penalty sensitivity: deferred workloads.",
"Figure 10. Lifecyclecompletion.":"Figure 10. Multi-epoch lifecycle: workload completion.",
"Figure 11. Lifecyclecarbon.":"Figure 11. Multi-epoch lifecycle: modeled carbon.",
"Figure 12. Lifecycledeferrals.":"Figure 12. Multi-epoch lifecycle: deferred workloads.",
"Figure 13. Lifecycletime.":"Figure 13. Multi-epoch lifecycle: scheduler decision time."
}
for p0 in d.paragraphs:
    if p0.text.strip() in fix:
        p0.text=fix[p0.text.strip()]
    if p0.text.strip().startswith('[7] Microsoft,'):
        p0.text=('[7] Microsoft, "Azure Traces for Packing 2020," Azure Public Dataset documentation. '
                 'The dataset contains VM requests, priority, lifetime and normalized resource-allocation information; '
                 'the dataset documentation asks researchers to cite Hadary et al. [13]. Available: '
                 'https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md.')
d.save(p)
print("Updated all figure captions and completed the Azure trace reference.")
