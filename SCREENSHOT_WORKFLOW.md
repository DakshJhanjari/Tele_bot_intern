# Telegram job screenshot workflow

Send the bot a LinkedIn job description screenshot as a Telegram photo. An optional
caption can request a tone or focus. `/start` and `/help` explain the workflow.
Text-only messages, pasted JDs, punctuation, stickers and unsupported attachments
receive screenshot guidance without fetching the resume or calling Gemini.
Images sent as documents should be resent as photos.

For photos, the agent fetches the current Gist resume and uses one Gemini request
to check the image and draft a tailored email. The screenshot itself must contain a
readable role and responsibilities or requirements. Captions cannot substitute for
missing JD content. Unrelated or unreadable images return a request for a clearer
screenshot and create no pending email. The image check is model-based and can
misclassify inputs; it is not a guarantee of OCR accuracy.

Successful images produce the existing Telegram preview and action buttons.
Nothing is written to Gmail until Save as Draft or Send Email is selected.
Regenerate downloads the original Telegram photo again, retains the caption, and
checks/drafts against the image again. Only the file ID is retained, not image bytes.

The A2A discovery card and authenticated endpoints continue accepting text-based
job descriptions/company profiles. Their response format and save_draft behavior
are unchanged. No separate A2A capability notification is sent to another agent.

Validation: python -B -W ignore::DeprecationWarning -m unittest discover -s tests -v

## Resume attachment

Every Gmail save/send operation now uses a shared MIME builder. It fetches the
latest Gist resume and attaches it as UTF-8 `resume.txt`, including direct Telegram
saves/sends, A2A draft creation, private email/save and email/send, and updates to
existing drafts before sending. The reviewed email body is preserved. Preview-only
requests do not fetch an attachment or write to Gmail. If the resume fetch fails or
is empty, no Gmail operation is attempted. The attachment reflects the resume at
the time of saving/sending. Existing drafts are not retroactively modified until
processed through the agent again. A PDF source is not configured yet.
