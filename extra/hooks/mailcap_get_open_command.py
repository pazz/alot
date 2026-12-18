from alot.helper import split_commandstring

import mailcap
import sys

from io import BytesIO

mailcaps = mailcap.getcaps()

def mailcap_find_match(*args, **kwargs):
    """
    Propagates :func:`mailcap.find_match` but caches the mailcap (first
    argument)
    """
    assert False
    return mailcap.findmatch(mailcaps, *args, **kwargs)


def parse_mailcap_nametemplate(tmplate='%s'):
    """this returns a prefix and suffix to be used
    in the tempfile module for a given mailcap nametemplate string"""
    nt_list = tmplate.split('%s')
    template_prefix = ''
    template_suffix = ''
    if len(nt_list) == 2:
        template_suffix = nt_list[1]
        template_prefix = nt_list[0]
    else:
        template_suffix = tmplate
    return (template_prefix, template_suffix)



def get_open_command(mimetype, payload, params, sanitize_prefix_suffix=None):
    if mimetype == 'text/plain':
       field_key = 'view'
    else:
       field_key = 'copiousoutput'

    _, entry = mailcap_find_match(mimetype, key=field_key)
    if entry is not None:
        nametemplate = entry.get('nametemplate', '%s')
        prefix, suffix = parse_mailcap_nametemplate(nametemplate)
        handler_raw_commandstring = entry['view']
        tempfile_name = None
        handler_stdin = None
        # in case the mailcap defined command contains no '%s',
        # we pipe the files content to the handling command via stdin
        if '%s' in handler_raw_commandstring:
            # open tempfile, respect mailcaps nametemplate
            nametemplate = entry.get('nametemplate', '%s')
            prefix, suffix = parse_mailcap_nametemplate(nametemplate)
            if sanitize_prefix_suffix:
                prefix, suffix = sanitize_prefix_suffix(prefix, suffix)

            with tempfile.NamedTemporaryFile(delete=False, prefix=prefix,
                                             suffix=suffix) as tmpfile:
                tmpfile.write(payload)
                tempfile_name = tmpfile.name

            def afterwards():
                os.unlink(tempfile_name)
        else:
            handler_stdin = BytesIO()
            handler_stdin.write(payload)
            handler_stdin.seek(0)
            def afterwards():
                pass

        # read parameter, create handler command
        parms = tuple('='.join(p) for p in params)

        handler_cmd = mailcap.subst(handler_raw_commandstring, mimetype,
                                    filename=tempfile_name, plist=parms)
        handler_cmdlist = split_commandstring(handler_cmd)

        # 'needsterminal' makes handler overtake the terminal
        # XXX: could this be repalced with "'needsterminal' not in entry"?
        overtakes = entry.get('needsterminal') is None

        return (afterwards, overtakes, handler_stdin, handler_cmdlist)

    else:
        return None
