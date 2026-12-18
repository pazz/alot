import unittest
from unittest import mock
import mailcap_get_open_command
from pathlib import Path
import email
from alot.db import utils
from email.message import EmailMessage
import textwrap
import tempfile
from alot.settings.manager import SettingsManager

def set_basic_headers(mail):
    mail['Subject'] = 'Test email'
    mail['To'] = 'foo@example.com'
    mail['From'] = 'bar@example.com'

def message_from_binary_file(filename):
    with (Path("tests/static/mail") / filename).open("rb") as file:
        return email.message_from_binary_file(
            file, _class=email.message.EmailMessage)

def _make_local_settings():
    config = textwrap.dedent("""\
        hooksfile = extra/hooks/mailcap_get_open_command.py
        [accounts]
            [[default]]
                realname = foo
                address = foo@example.com
                sendmail_command = /bin/true
        """)

    # Allow settings.reload to work by not deleting the file until the end
    with tempfile.NamedTemporaryFile(mode='w+', delete=False) as f:
        f.write(config)
    #self.addCleanup(os.unlink, f.name)

    # Set the gpg_key separately to avoid validation failures
    manager = SettingsManager()
    manager.read_config(f.name)
    manager.get_accounts()[0].gpg_key = mock.sentinel.gpg_key
    return manager

class TestMailcap(unittest.TestCase):

    @mock.patch('alot.db.utils.settings.hooks.mailcap_find_match', mock.Mock(return_value=(None, {'view': 'sed "s/!/?/"'})))
    @mock.patch('alot.db.utils.settings', _make_local_settings())
    def test_utf8_plaintext_mailcap(self):
        """
        Handle unicode correctly in the presence of a text/plain mailcap entry.

        https://github.com/pazz/alot/issues/1522
        """
        mail = message_from_binary_file('utf8.eml')
        body_part = utils.get_body_part(mail)
        actual = utils.extract_body_part(body_part)
        expected = "Liebe Grüße?\n"

        self.assertEqual(actual, expected)

    @mock.patch('alot.db.utils.settings.hooks.mailcap_find_match', mock.Mock(return_value=(None, {'view': 'sed "s/ is/ was/"'})))
    @mock.patch('alot.db.utils.settings', _make_local_settings())
    def test_plaintext_mailcap(self):
        expected = 'This was an email\n'
        mail = EmailMessage()
        set_basic_headers(mail)
        mail.set_content('This is an email')
        body_part = utils.get_body_part(mail)
        actual = utils.extract_body_part(body_part)
        self.assertEqual(actual, expected)

    @mock.patch('alot.db.utils.settings.hooks.mailcap_find_match',
                mock.Mock(return_value=(None, {'view': 'cat'})))
    @mock.patch('alot.db.utils.settings', _make_local_settings())
    def test_plaintext_mailcap_wo_content_type(self):
        with open('tests/static/mail/basic.eml') as fp:
            mail = email.message_from_file(fp,
                    _class=email.message.EmailMessage)
        body_part = utils.get_body_part(mail)
        actual = utils.extract_body_part(body_part)
        expected = 'test body\n'
        self.assertEqual(actual, expected)

