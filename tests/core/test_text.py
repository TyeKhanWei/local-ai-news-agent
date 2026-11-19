from ai_workspace.core import text


def test_plain_text_keeps_the_words_and_drops_the_markup():
    html = "<p>Model <b>re</b>leased &amp; tested.</p><p>Second&nbsp;paragraph.</p>"

    assert text.plain_text(html) == "Model released & tested. Second paragraph."


def test_plain_text_drops_scripts_and_styles():
    html = "<style>p {color: red}</style><p>Kept.</p><script>alert('x')</script>"

    assert text.plain_text(html) == "Kept."


def test_plain_text_drops_the_line_a_feed_adds_after_the_post():
    html = (
        "<p>The real teaser.</p>"
        '<p>The article <a href="https://example.com/a">A title</a> appeared first on'
        ' <a href="https://example.com">Example</a>.</p>'
    )

    assert text.plain_text(html) == "The real teaser."


def test_plain_text_keeps_an_ordinary_sentence_that_starts_the_same_way():
    assert (
        text.plain_text("<p>The post office reopened.</p>")
        == "The post office reopened."
    )


def test_page_text_keeps_only_the_paragraphs_of_a_web_page():
    html = (
        "<nav><a href='/'>Home</a> Menu</nav>"
        "<article><h1>Headline</h1><p>First <b>real</b> paragraph.</p>"
        "<div>Share this</div><p>Second paragraph.</p></article>"
        "<script>track()</script><footer>Copyright</footer>"
    )

    assert text.page_text(html) == "First real paragraph. Second paragraph."
