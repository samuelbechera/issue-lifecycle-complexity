# Research Plan

## 1. Research Topic

**Issue Lifecycle Complexity in Open-Source GitHub Projects**

## 2. Research Aim

The aim of this study is to investigate the complexity of GitHub issue lifecycles, identify common lifecycle patterns, and examine how lifecycle complexity varies across issue types and relates to issue lifetime.

## 3. Research Questions

**RQ1:** What are the most common lifecycle patterns of GitHub issues?

**RQ2:** How does issue lifecycle complexity differ across different issue types?

**RQ3:** Is issue lifecycle complexity associated with issue lifetime?

## 4. Data Collection

The study will collect data from multiple open-source repositories hosted on GitHub. The GitHub REST API will be used to retrieve issue information and available lifecycle events.

For each issue, the study will collect relevant attributes, including:

- Repository name and issue identifier.
- Issue type or category.
- Creation and closure timestamps.
- Number of comments.
- Available lifecycle events, such as label changes, assignments, reopening, and closure.

The initial phase will use a small pilot sample from several repositories. The final number of repositories and issues will be determined after evaluating data availability and quality.

## 5. Lifecycle Reconstruction

The collected events will be normalized into a consistent set of event categories and ordered chronologically.

Examples of lifecycle patterns include:

- CREATE → COMMENT → CLOSE
- CREATE → LABEL → COMMENT → CLOSE
- CREATE → ASSIGN → COMMENT → REOPEN → CLOSE

Repeated events will be handled consistently to make patterns comparable across issues.

## 6. Lifecycle Complexity

Lifecycle complexity will initially be measured using two indicators:

1. **Event count:** the number of relevant lifecycle events associated with an issue, excluding its initial creation.
2. **Event-type diversity:** the number of distinct lifecycle event categories observed during the issue's lifetime.

These indicators will initially be analyzed separately. Their suitability will be evaluated during the pilot study before deciding whether to combine them into a single complexity score.

## 7. Analysis Methods

**RQ1 – Common lifecycle patterns**

Descriptive statistics and sequence-frequency analysis will be used to identify the most frequent lifecycle patterns. Results will be presented using frequency tables and visualizations.

**RQ2 – Complexity across issue types**

Lifecycle complexity indicators will be compared across issue types. The Kruskal–Wallis test will be considered for comparing multiple groups, followed by suitable post-hoc comparisons if statistically significant differences are found.

**RQ3 – Complexity and issue lifetime**

Issue lifetime will be calculated as the time between creation and closure. Spearman's rank correlation will be used to examine the association between lifecycle complexity and issue lifetime.

## 8. Tools

- Python for data collection and processing.
- GitHub REST API for accessing repository data.
- pandas for data manipulation.
- SciPy for statistical analysis.
- Matplotlib for visualizations.

## 9. Expected Results

The study is expected to identify common issue lifecycle patterns, reveal differences in lifecycle complexity between issue types, and establish whether lifecycle complexity is associated with issue lifetime.

## 10. Threats to Validity

Potential limitations include differences in repository practices, inconsistent issue classifications, missing historical events, automated activity by bots, and the fact that the proposed complexity indicators may not capture every aspect of lifecycle complexity.