import html
import random
import re
import unittest

from treerequests.session import smarttrim


def old_smarttrim(src):
    # implementation before <pre>/<textarea> whitespace was kept
    return " ".join(
        src.translate(str.maketrans("\t\n\r\a\v\f\v", "       ", "")).split()
    )


def pre_text(src):
    # text of the first <pre>, as an HTML parser would see it
    m = re.search(r"<pre\b[^>]*>(.*?)</pre>", src, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))


class TestSmarttrim(unittest.TestCase):
    def test_docstring_example(self):
        self.assertEqual(smarttrim(" \v i am a   \a \n \n \a test  \a "), "i am a test")

    def test_unchanged_without_preserved_elements(self):
        rng = random.Random(0)
        alphabet = "ab <>/=\"'\t\n\r\a\v\f\xa0 divcode"
        for _ in range(20000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 40)))
            self.assertEqual(smarttrim(s), old_smarttrim(s), repr(s))

    def test_pre_whitespace_is_kept_as_references(self):
        src = "<div>\n  a  </div><pre>line 1\n  line 2\n\tend</pre>\n<p> b </p>"
        self.assertEqual(
            smarttrim(src),
            "<div> a </div><pre>line&#32;1&#10;&#32;&#32;line&#32;2&#10;&#9;end</pre> <p> b </p>",
        )
        self.assertEqual(pre_text(smarttrim(src)), "line 1\n  line 2\n\tend")

    def test_result_has_no_raw_newline(self):
        # callers split reliq output on "\n", page content must not contain any
        src = "<pre>a\nb\r\nc</pre>\n<textarea>\n x \n</textarea>"
        self.assertNotIn("\n", smarttrim(src))
        self.assertNotIn("\r", smarttrim(src))

    def test_tags_inside_pre_are_untouched(self):
        src = '<pre class="c" data-lang=""><code class="x y">a b\n<span class="k">c</span></code></pre>'
        self.assertEqual(
            smarttrim(src),
            '<pre class="c" data-lang=""><code class="x y">a&#32;b&#10;<span class="k">c</span></code></pre>',
        )

    def test_textarea_and_case(self):
        src = 'x <TEXTAREA name="t">\n keep</TEXTAREA>  y <Pre>1\n2</pRe> z'
        self.assertEqual(
            smarttrim(src), 'x <TEXTAREA name="t">&#10;&#32;keep</TEXTAREA> y <Pre>1&#10;2</pRe> z'
        )

    def test_several_blocks(self):
        self.assertEqual(
            smarttrim("<pre>a\nb</pre>\n\n<pre>c\n\nd</pre>"),
            "<pre>a&#10;b</pre> <pre>c&#10;&#10;d</pre>",
        )

    def test_unterminated_pre_is_trimmed_as_before(self):
        src = "<pre>a\n  b"
        self.assertEqual(smarttrim(src), old_smarttrim(src))

    def test_preformatted_is_not_pre(self):
        src = "<preformatted>a\n  b</preformatted>"
        self.assertEqual(smarttrim(src), old_smarttrim(src))

    def test_xenforo_code_block(self):
        # excerpt from a XenForo 2 thread (forums.servethehome.com)
        src = (
            '<div class="bbCodeBlock bbCodeBlock--code">\n\t<div class="bbCodeBlock-title">Code:</div>\n'
            '\t<div class="bbCodeBlock-content" dir="ltr">\n'
            '\t\t<pre class="bbCodeCode" dir="ltr" data-xf-init="code-block" data-lang="">'
            "<code>vlan 10 by port\n tagged ethe 1/1/1\n router-interface ve 10\n!</code></pre>\n\t</div>\n</div>"
        )
        out = smarttrim(src)
        self.assertEqual(pre_text(out), "vlan 10 by port\n tagged ethe 1/1/1\n router-interface ve 10\n!")
        self.assertTrue(out.startswith('<div class="bbCodeBlock bbCodeBlock--code"> <div class="bbCodeBlock-title">'))


if __name__ == "__main__":
    unittest.main()
