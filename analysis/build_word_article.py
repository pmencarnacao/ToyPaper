from __future__ import annotations

import datetime as dt
import html
import os
import struct
import zipfile


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "paper", "main.docx")
FIG1 = os.path.join(ROOT, "paper", "figures", "fig1_satisfaction_by_ai_use.png")
FIG2 = os.path.join(ROOT, "paper", "figures", "fig2_years_experience.png")


TITLE = (
    "AI-tool adoption and self-reported job satisfaction among professional "
    "software developers: a descriptive analysis of the Stack Overflow Annual "
    "Developer Survey"
)


def png_size(path: str) -> tuple[int, int]:
    with open(path, "rb") as f:
        sig = f.read(24)
    if sig[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {path}")
    width, height = struct.unpack(">II", sig[16:24])
    return width, height


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def run(text: str, bold: bool = False, italic: bool = False) -> str:
    props = []
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    return f"<w:r>{rpr}<w:t xml:space=\"preserve\">{esc(text)}</w:t></w:r>"


def paragraph(text: str = "", style: str | None = None, jc: str | None = None) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if jc:
        ppr.append(f'<w:jc w:val="{jc}"/>')
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr_xml}{run(text)}</w:p>"


def rich_paragraph(parts: list[tuple[str, dict]], style: str | None = None, jc: str | None = None) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if jc:
        ppr.append(f'<w:jc w:val="{jc}"/>')
    ppr_xml = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr_xml}{''.join(run(text, **fmt) for text, fmt in parts)}</w:p>"


def heading(text: str) -> str:
    return paragraph(text, style="Heading1")


def caption(text: str) -> str:
    return paragraph(text, style="Caption", jc="center")


def image_paragraph(rid: str, path: str, width_inches: float = 5.6) -> str:
    width_px, height_px = png_size(path)
    cx = int(width_inches * 914400)
    cy = int(cx * height_px / width_px)
    name = os.path.basename(path)
    return f"""
<w:p>
  <w:pPr><w:jc w:val="center"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:docPr id="{1 if rid == 'rIdFig1' else 2}" name="{esc(name)}"/>
        <wp:cNvGraphicFramePr/>
        <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:nvPicPr>
                <pic:cNvPr id="0" name="{esc(name)}"/>
                <pic:cNvPicPr/>
              </pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="{rid}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>
"""


def bullet(text: str) -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="BodyText"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>{run(text)}</w:p>'


def document_xml() -> str:
    body: list[str] = []
    body.append(paragraph(TITLE, style="Title", jc="center"))
    body.append(paragraph("Author One; Author Two", style="Subtitle", jc="center"))
    body.append(paragraph("Universidade Catolica Portuguesa", style="Subtitle", jc="center"))
    body.append(paragraph("Abstract", style="Heading1"))
    body.append(paragraph(
        "We use the Stack Overflow Annual Developer Survey to describe the relationship between professional "
        "developers' reported adoption of AI coding tools and their reported job satisfaction, controlling for "
        "years of professional experience and primary developer role. We document a small positive cross-sectional "
        "association. The analysis is descriptive: the survey is observational, selection into the survey is not "
        "random, and both AI-tool adoption and satisfaction are self-reported. We discuss the limits this design "
        "imposes on causal interpretation. This paper is a teaching artefact produced for a seminar on AI for "
        "research; it is not intended for publication."
    ))

    body.append(heading("Introduction"))
    body.extend(paragraph(p) for p in [
        "AI coding tools have moved quickly from novelty to routine infrastructure in many software teams. For developers, these tools may change day-to-day work by altering how code is searched, drafted, reviewed, and debugged. A natural descriptive question is whether developers who report using AI tools also report different levels of job satisfaction.",
        "This paper does not estimate a causal effect. The Stack Overflow Annual Developer Survey is observational and self-reported, so adoption of AI tools is not randomly assigned and satisfaction is not independently measured. The analysis therefore documents a cross-sectional association between reported AI-tool use and reported job satisfaction among professional developers, while controlling for reported years of professional experience and primary developer role.",
        "The contribution is mainly pedagogical. We use a real public dataset to show a transparent workflow from data inspection, to a small regression, to figures and paper prose. The intended lesson is not that the estimate settles a substantive question about AI tools, but that even a toy empirical paper should state its sample, variables, assumptions, and limitations plainly.",
    ])

    body.append(heading("Data"))
    body.extend(paragraph(p) for p in [
        "The data come from the 2025 Stack Overflow Annual Developer Survey (Stack Overflow 2025). The public CSV used here contains 49,191 responses and 172 columns. The survey records respondents' demographics, employment status, developer role, technology use, AI-tool use, and self-reported job satisfaction. Stack Overflow distributes the survey data under the ODbL 1.0 and DbCL 1.0 licenses, as noted in the survey documentation.",
        "The analysis sample is restricted to respondents whose main-branch response says that they are developers by profession. This leaves 37,467 professional developer responses before variable filtering. We then drop observations with missing values for reported AI-tool use, job satisfaction, years of professional experience, or primary developer role. The resulting analysis frame contains 24,354 respondents.",
        "The outcome is JobSat, a self-reported job-satisfaction score. The main explanatory variable is based on AISelect; we code an indicator equal to one when the respondent reports using AI tools daily, weekly, or monthly or infrequently, and zero when the respondent reports not using AI tools. We use WorkExp for years of professional experience because this CSV contains WorkExp and YearsCode, but not YearsCodePro. Primary developer role is measured by DevType.",
    ])

    body.append(heading("Method"))
    body.append(paragraph(
        "We estimate an ordinary least squares regression of self-reported job satisfaction on an indicator for reported AI-tool use, reported years of professional experience, and fixed effects for primary developer role. In notation, the estimating equation is JobSat_i = alpha + beta AIUse_i + gamma WorkExp_i + delta_DevType_i + epsilon_i. The coefficient of interest is beta, the adjusted difference in reported job satisfaction between respondents who report using AI tools and respondents who report not using them."
    ))
    body.append(paragraph(
        "This specification is descriptive. The controls adjust for two observed features that are plausibly related to satisfaction and tool adoption: experience and role. They do not solve selection into AI-tool use, omitted variables, self-reporting, or the fact that all variables are observed at one point in time. The coefficient should therefore be read as a conditional cross-sectional association, not as an estimate of the effect of AI-tool use."
    ))

    body.append(heading("Results"))
    body.extend(paragraph(p) for p in [
        "Figure 1 shows mean job satisfaction by reported AI-tool use. Respondents who report using AI tools daily have the highest mean satisfaction in the analysis frame, 7.2975 on the JobSat scale. Weekly users have a mean of 7.1493, monthly or infrequent users have a mean of 7.1099, respondents who do not use AI tools and do not plan to have a mean of 7.1345, and respondents who do not use AI tools but plan to soon have a mean of 7.1233. These differences are small relative to the scale, but the ordering is consistent with a modest positive association for current AI-tool users.",
        "Figure 2 describes the distribution of reported years of professional experience in the analysis sample. The mean reported value is 13.6032 years and the median is 11 years. This motivates including experience as a control: AI-tool use and satisfaction may both vary across career stages, and a raw comparison by AI-use category would mix tool adoption with experience composition.",
        "The regression estimate is similar in sign to the descriptive comparison. In the OLS specification with WorkExp and DevType fixed effects, the coefficient on AI-tool use is 0.150722, with a standard error of 0.032552 and a p-value of 3.65304 x 10^-6. The regression uses 24,354 observations. Thus, controlling for reported professional experience and primary developer role does not change the positive sign or conventional statistical significance of the association. The estimate remains a descriptive association, not a causal claim.",
    ])
    body.append(image_paragraph("rIdFig1", FIG1))
    body.append(caption("Figure 1. Self-reported job satisfaction by reported AI-tool use, analysis sample."))
    body.append(image_paragraph("rIdFig2", FIG2))
    body.append(caption("Figure 2. Distribution of years of professional coding experience in the analysis sample."))

    body.append(heading("Limitations"))
    body.extend(paragraph(p) for p in [
        "The central limitation is that this design cannot support causal interpretation. Selection into the Stack Overflow survey is not random: developers decide whether to encounter, open, and complete the survey. The analysis sample may therefore differ from the population of professional developers in ways that are related to both AI-tool use and job satisfaction.",
        "Both sides of the relationship are self-reported. AI-tool adoption comes from a survey response rather than observed tool logs, and job satisfaction comes from the respondent's own rating rather than an external measure of well-being or working conditions. Measurement error or differences in how respondents interpret the response categories could affect the estimated association.",
        "There is also no instrument or other source of exogenous variation in AI-tool adoption. Developers who use AI tools may differ from non-users in team culture, employer policies, technical environment, ability, curiosity, workload, or general openness to new tools. Those omitted variables are plausibly correlated with both adoption and satisfaction. Finally, the data are cross-sectional, so we do not observe whether satisfaction changed before or after adoption. For all of these reasons, the estimate should be read as a documented association in this survey sample, not evidence that AI tools increase job satisfaction.",
    ])

    body.append(heading("Conclusion"))
    body.extend(paragraph(p) for p in [
        "In this analysis of professional developers in the Stack Overflow Annual Developer Survey, reported AI-tool use is positively associated with self-reported job satisfaction. The adjusted OLS coefficient is 0.150722 with a standard error of 0.032552 in a sample of 24,354 respondents, controlling for reported years of professional experience and primary developer role. This is a small positive cross-sectional association, not evidence that AI-tool use causes higher satisfaction.",
        "As a teaching artefact, the paper illustrates the full empirical writing loop: inspect a public dataset, define an analysis frame, produce figures, estimate a simple model, and write down the limitations before the result is overstated. The most important lesson is methodological restraint. A clean workflow and a statistically significant coefficient do not remove the need to be explicit about selection, self-reporting, omitted variables, and cross-sectional design.",
    ])

    body.append(heading("References"))
    body.append(paragraph(
        "Stack Overflow. 2025. Annual Developer Survey 2025. https://survey.stackoverflow.co/. Licensed under ODbL 1.0 and DbCL 1.0."
    ))

    sect = """
<w:sectPr>
  <w:pgSz w:w="12240" w:h="15840"/>
  <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/>
  <w:cols w:space="720"/>
  <w:docGrid w:linePitch="360"/>
</w:sectPr>
"""
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
  xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
  xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
  xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
<w:body>
{''.join(body)}
{sect}
</w:body>
</w:document>
"""


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/><w:color w:val="000000"/></w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="160"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/><w:color w:val="0B2545"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:i/><w:sz w:val="22"/><w:color w:val="555555"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="320" w:after="160"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/><w:color w:val="2E74B5"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="80" w:after="160"/></w:pPr><w:rPr><w:i/><w:sz w:val="20"/><w:color w:val="555555"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:style>
</w:styles>
"""


def numbering_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="1">
    <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
</w:numbering>
"""


def write_docx() -> None:
    if not os.path.exists(FIG1) or not os.path.exists(FIG2):
        raise SystemExit("Missing PNG figure(s); run pdftoppm conversion first.")

    now = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""
    doc_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
  <Relationship Id="rIdFig1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/fig1_satisfaction_by_ai_use.png"/>
  <Relationship Id="rIdFig2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/fig2_years_experience.png"/>
</Relationships>
"""
    core = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>{esc(TITLE)}</dc:title>
  <dc:creator>Codex</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>
"""
    app = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Codex</Application>
  <DocSecurity>0</DocSecurity>
  <ScaleCrop>false</ScaleCrop>
</Properties>
"""

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
        z.writestr("word/document.xml", document_xml())
        z.writestr("word/styles.xml", styles_xml())
        z.writestr("word/numbering.xml", numbering_xml())
        z.writestr("docProps/core.xml", core)
        z.writestr("docProps/app.xml", app)
        z.write(FIG1, "word/media/fig1_satisfaction_by_ai_use.png")
        z.write(FIG2, "word/media/fig2_years_experience.png")
    print(OUT)


if __name__ == "__main__":
    write_docx()
