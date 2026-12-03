import base64
import os
import unittest
from email import message_from_bytes
from email.policy import default
from unittest.mock import Mock, patch
import test_timeouts
import gmail_integration
import email_actions
from email_message import build_email_message


class ResumeAttachmentTests(unittest.TestCase):
    resume = 'Candidate résumé\nEducation and experience — current version.'

    def assert_message(self, raw):
        message = message_from_bytes(base64.urlsafe_b64decode(raw), policy=default)
        self.assertEqual(message['Subject'], 'Reviewed subject')
        self.assertEqual(message['To'], 'person@example.com')
        self.assertEqual(message.get_body(preferencelist=('plain',)).get_content().rstrip('\n'), 'Exact reviewed body')
        attachments = list(message.iter_attachments())
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0].get_filename(), 'resume.txt')
        self.assertEqual(attachments[0].get_content_type(), 'text/plain')
        self.assertEqual(attachments[0].get_payload(decode=True), self.resume.encode('utf-8'))

    def test_direct_drafts_and_sends_attach_resume(self):
        for operation in ['create_draft','send_email']:
            with self.subTest(operation=operation),patch('email_message._get_resume',return_value=self.resume),patch.object(gmail_integration,'get_gmail_service') as get:
                getattr(gmail_integration,operation)('Reviewed subject','Exact reviewed body','person@example.com')
                users=get.return_value.users.return_value
                if operation=='create_draft': raw=users.drafts.return_value.create.call_args.kwargs['body']['message']['raw']
                else: raw=users.messages.return_value.send.call_args.kwargs['body']['raw']
                self.assert_message(raw)

    def test_private_save_send_and_existing_draft_update_attach_resume(self):
        for action in ['save','send']:
            for existing in [False,True]:
                email_actions._requests.clear()
                params={'token':'test-key','request_id':'unique','subject':'Reviewed subject','body':'Exact reviewed body','recipient':'person@example.com'}
                if existing:params['draft_id']='existing-draft'
                with self.subTest(action=action,existing=existing),patch.dict(os.environ,{'A2A_EMAIL_ACTION_TOKEN':'test-key'}),patch('email_message._get_resume',return_value=self.resume) as resume,patch.object(email_actions,'get_gmail_service') as get:
                    drafts=get.return_value.users.return_value.drafts.return_value
                    drafts.create.return_value.execute.return_value={'id':'new-draft'}
                    drafts.send.return_value.execute.return_value={'id':'sent'}
                    result=email_actions.perform(action,params)
                    self.assertTrue(result['success'])
                    write=drafts.update if existing else drafts.create
                    self.assert_message(write.call_args.kwargs['body']['message']['raw'])
                    self.assertEqual(email_actions.perform(action,params),result)
                    resume.assert_called_once()
                    write.assert_called_once()
                    if action=='save':drafts.send.assert_not_called()

    def test_resume_failure_prevents_all_gmail_operations(self):
        for operation in ['create_draft','send_email']:
            with self.subTest(operation=operation),patch('email_message._get_resume',side_effect=ValueError('Unavailable')),patch.object(gmail_integration,'get_gmail_service') as get:
                with self.assertRaises(ValueError):getattr(gmail_integration,operation)('Subject','Body','person@example.com')
                get.assert_not_called()
        email_actions._requests.clear()
        with patch.dict(os.environ,{'A2A_EMAIL_ACTION_TOKEN':'test-key'}),patch('email_message._get_resume',side_effect=ValueError('Unavailable')),patch.object(email_actions,'get_gmail_service') as get:
            outcome=email_actions.perform('send',{'token':'test-key','request_id':'failed','subject':'Subject','body':'Body','recipient':'person@example.com'})
            self.assertFalse(outcome['success']);get.assert_not_called()

    def test_attachment_uses_fresh_resume_for_each_new_message(self):
        with patch('email_message._get_resume',side_effect=['Version one','Version two']):
            messages=[build_email_message('Subject','Body') for _ in range(2)]
        self.assertEqual([next(m.iter_attachments()).get_payload(decode=True) for m in messages],[b'Version one',b'Version two'])

    def test_empty_resume_is_not_sent(self):
        with patch('email_message._get_resume',return_value='   '):
            with self.assertRaises(ValueError):build_email_message('Subject','Body')
