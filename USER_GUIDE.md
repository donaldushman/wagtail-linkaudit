# Wagtail Link Audit — User Guide

## Introduction

Wagtail Link Audit helps maintain the quality of your website by identifying broken or potentially problematic links.

The application periodically scans your website, checks internal and external links, and records any problems it encounters. Results are available directly within the Wagtail administration interface, where content managers can investigate issues, document their findings, and track their resolution.

Not every reported link is actually broken. Some websites restrict automated requests or experience temporary service interruptions. Link Audit helps identify potential problems, but some results require manual review.

## Getting Started

Log in to Wagtail and navigate to:

**Settings → Link Audit**

Depending on your assigned permissions, you may have access to the following sections:

- **Broken Links:** Review and manage detected link problems.
- **Scans:** View historical website audits and their results.
- **Whitelisted URLs:** Manage links that should be excluded from future reports.
- **Email Recipients:** Manage who receives scan notifications.
- **All URLs:** View the URLs checked during website scans.

Most content managers will primarily work with the Broken Links and Scans sections.

## Understanding Scan Results

A scan represents a single audit of your website. Scans are typically scheduled automatically, although the frequency may vary by website.

The Scans section provides the following information:

| Column | Description |
|---|---|
| Started at | When the scan began. |
| Hosts | Website hostnames included in the scan. |
| Finished at | When the scan finished. |
| Status | Whether the scan is running, completed, or failed. |
| Pages scanned | The number of website pages crawled. |
| Total URLs | The number of URL records collected during the scan. |
| Critical | The number of critical link problems, excluding whitelisted results. |
| Needs Review | The number of reported problems that have not been marked as fixed or whitelisted. |

Select **View Broken Links** to review the results associated with a particular scan.

You will generally want to begin with the most recent completed scan.

## Understanding Broken Links

Each reported link includes information to help you identify and investigate the problem.

| Field | Description |
|---|---|
| Target URL | The destination that returned an error. |
| Source URL | The website page containing the link. |
| Severity | A classification indicating the type of problem detected. |
| HTTP status code | The response received from the destination. |
| Review status | The current status of the investigation. |
| Scan | The website audit that detected the problem. |
| Reviewed | The user and date associated with the most recent review status change. |

The distinction between the source and target URLs is important. The target URL is the problematic destination, while the source URL helps you locate the content that may need to be corrected.

## Understanding Severity

Link Audit groups detected problems into three severity classifications.

### Critical

These problems should generally be reviewed first. They may indicate missing pages, removed documents, invalid URLs, or destinations that could not be reached.

### Investigate

These problems require further investigation. The destination may be functioning correctly for website visitors but may restrict automated requests or require authentication.

### Error

These links returned other unexpected responses. Some may be caused by temporary problems with the destination website.

Severity helps prioritize your review but does not necessarily indicate whether a link is genuinely broken.

### Common HTTP Status Codes

| Code | Meaning | Suggested action |
|---|---|---|
| 0 | No response received | Check whether the destination is reachable. |
| 400 | Bad Request | Check the URL for errors. |
| 401 | Unauthorized | Determine whether authentication is expected. |
| 403 | Forbidden | Open the link manually to determine whether it works for visitors. |
| 404 | Not Found | Locate an updated destination or remove the link. |
| 410 | Gone | Locate a replacement or remove the link. |
| 429 | Too Many Requests | Check the link manually or try again later. |
| 500 | Internal Server Error | Check the destination again later. |
| 503 | Service Unavailable | Check whether the destination is temporarily unavailable. |

A status code of 0 is used by Link Audit to indicate that an HTTP response could not be obtained. It is not an actual HTTP status code.

## Reviewing Broken Links

The following process is recommended when reviewing a reported link:

1. Open the target URL in your browser.
2. Determine whether the destination works as expected for its intended audience.
3. If the link is broken, open the source URL to locate the affected content.
4. Edit the affected content in Wagtail, replacing or removing the problematic link.
5. Publish the updated content and verify that the correction works.
6. Return to Link Audit and mark the result as Fixed.

If additional investigation is needed, mark the result as Under Review and add notes describing your findings.

If the destination works correctly but consistently rejects automated link checking, whitelisting may be appropriate.

If you cannot locate or edit the affected content, contact your website administrator.

## Review Statuses

Each reported link has a review status that helps content managers track their progress.

### New — Needs Review

The problem has been detected but has not yet been investigated.

### Under Review

The problem is being investigated or requires additional information before it can be resolved.

Use the Notes field to document your findings, outstanding questions, or planned corrections.

### Fixed

The underlying problem has been corrected. This may involve updating a URL, replacing a document, or removing an outdated link.

Marking a result as Fixed does not automatically repair the link on your website. The content must be corrected separately.

### Whitelisted

The URL has been identified as an acceptable exception to automated link checking.

Use the Whitelist URL action when a destination should be excluded from future reports. Changing the review status alone does not create a URL exclusion rule.

## Using Review Notes

Review notes allow content managers to document their findings and communicate with others responsible for maintaining the website.

Examples of useful review notes include:

- Replaced the outdated document with the current version.
- External website appears to block automated requests but works correctly in a browser.
- Waiting for the destination website to become available again.
- Contacted the program manager to request an updated resource.
- Removed the link because the referenced event has ended.

When a review status changes, Link Audit automatically records the responsible user and the date of the change.

Scanner-generated information, such as the original URLs and HTTP status code, is protected from manual modification through the Wagtail administration interface.

## Searching and Filtering Results

The Broken Links interface includes search and filtering tools to help you locate specific problems.

Results can be filtered by:

- Scan
- Review status
- HTTP status code

You can also search for specific URLs or review notes.

For routine maintenance, begin by selecting the most recent completed scan and reviewing results with a status of New — Needs Review.

Results can also be exported to CSV for additional analysis or reporting.

## Managing Whitelisted URLs

Some websites consistently restrict automated link checking even though their pages are accessible to visitors.

Whitelisting allows these known exceptions to be excluded from future reports.

Two types of URL exclusions are supported:

- **Exact:** Excludes a specific URL.
- **Prefix:** Excludes URLs beginning with a specified address.

Exact exclusions are generally preferred because they affect only the identified destination. Prefix exclusions should be used carefully because they may prevent other legitimate problems from being reported.

Before whitelisting a URL:

- Confirm that it works correctly for its intended audience.
- Determine whether the reported problem is caused by automated request restrictions.
- Document the reason for the exclusion.

Do not whitelist a genuinely broken link simply to remove it from the results.

Website administrators may also configure domain-wide exclusions when appropriate.

## Email Notifications

Depending on your website's configuration, you may receive an email notification when a scan completes.

The notification provides a summary of the scan results and a link to the associated broken links in Wagtail.

When you receive a notification:

1. Review the scan summary.
2. Open the link to the scan results.
3. Prioritize critical problems.
4. Investigate and resolve outstanding issues.
5. Update review statuses and notes as appropriate.

You do not need to respond to the notification email.

## Recommended Maintenance Practices

Regularly reviewing scan results helps prevent outdated links from accumulating and improves the experience of website visitors.

- Review the most recent completed scan regularly.
- Prioritize critical problems.
- Verify reported links manually before making changes.
- Correct the underlying website content before marking a problem as Fixed.
- Document issues that require further investigation.
- Use whitelisting sparingly.
- Contact your website administrator if you encounter problems you cannot resolve.

## Frequently Asked Questions

### Why is a link reported as broken when it works in my browser?

Some websites treat automated requests differently from requests made by regular website visitors. They may block automated tools, require authentication, or limit how frequently requests can be made.

If the destination consistently works for its intended audience, it may be appropriate to whitelist the URL.

### Does marking a link as Fixed repair it?

No. Marking a link as Fixed updates its review status. You must separately correct or remove the link in the website content.

### Why is a previously fixed link still visible?

Link Audit retains historical scan results. Correcting a link does not remove the original record from an earlier scan.

A subsequent scan will help confirm whether the problem has been resolved.

### Why does the same broken link appear in multiple scans?

Each scan records the problems detected at the time it runs. If a link remains broken, it may appear in multiple historical scans.

### Why can't I edit certain fields?

Information collected by the scanner is intentionally protected to preserve the accuracy of historical scan results. Content managers can update review statuses and notes without modifying the original findings.

### Why can't I see all the Link Audit options?

Access is controlled by your assigned Wagtail permissions. Some administrative functions may only be available to website administrators.

### Can I start a new scan?

Scans are generally managed through the website's automated scheduling process. Contact your website administrator if an additional scan is needed.

### What if I cannot resolve a reported problem?

Mark the result as Under Review, document your findings in the Notes field, and contact your website administrator for assistance.

## Additional Information

Wagtail Link Audit is an open-source application distributed under the MIT license.

Developer documentation, installation instructions, and source code are available in the [Wagtail Link Audit GitHub repository](https://github.com/donaldushman/wagtail-linkaudit).