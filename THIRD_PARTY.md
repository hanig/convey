# Third-party notices

[Upstream](UPSTREAM.md) maps each adaptation to the files that ship. The license and notice files below preserve the terms from the inspected revisions; they do not set a license for Convey as a whole.

| Source at inspected revision | Adapted scope and license | Preserved text |
|---|---|---|
| `K-Dense-AI/scientific-agent-skills` @ `c21d13b3cc2894680229ba9959a53281acb9200e` | Guidance from `scientific-visualization`, `scientific-schematics`, `scientific-writing`; MIT, Copyright (c) 2025 K-Dense Inc. | Upstream `LICENSE.md` → [MIT license](LICENSES/k-dense-MIT.md) |
| `anthropics/skills` @ `e4bb5d960d87126ff3b3a8af1a104b7db67560ba` | Guidance from `skills/frontend-design` only; Apache-2.0. | Upstream `skills/frontend-design/LICENSE.txt` → [component license](LICENSES/anthropic-frontend-design-Apache-2.0.txt) |
| `pbakaus/impeccable` @ `2fc5e1459efbbf06d92c7306517c286bf12490cf` | Selected guidance from `skill/SKILL.src.md` and `skill/reference/craft-floor.md`; Apache-2.0, Copyright 2025 Paul Bakaus. | Upstream `LICENSE` → [Apache license](LICENSES/impeccable-Apache-2.0.txt); `NOTICE.md` → [upstream NOTICE](LICENSES/impeccable-NOTICE.md) |
| `alstonlo/camera-ready` @ `e621df78e360098cf7175b155de732a757b997fb` | Selected manuscript-editing guidance; MIT, Copyright (c) 2026 Alston Lo. | Upstream `LICENSE` → [MIT license](LICENSES/camera-ready-MIT.md) |
| Arc Institute preprint survey | Local empirical design reference; no preprint materials redistributed. | [Survey scope](UPSTREAM.md#arc-institute-preprint-survey); no third-party license asserted. |

Impeccable's upstream NOTICE describes mobile references, extension fonts, and consent rules that Convey does not import. It is preserved for provenance, not as a list of components shipped by Convey.

The [synthetic example](examples/) figure PDF/EPS and illustration PDF embed subsets of DejaVu Sans and DejaVu Sans Bold 2.35, using the font files bundled with [Matplotlib 3.11.2](https://github.com/matplotlib/matplotlib/tree/d3ca9172e392048ec242b90e8423e88d1a3000b2/lib/matplotlib/mpl-data/fonts/ttf). The [bundled font notice](#dejavu-font-notice) preserves the Bitstream Vera and Arev copyright and license texts and the public-domain status of DejaVu changes. No standalone font files are included. The DejaVu 2.35 release is pinned at [`e055422f2643c8dc4718fb2269daeb3f707ccc4b`](https://github.com/dejavu-fonts/dejavu-fonts/tree/e055422f2643c8dc4718fb2269daeb3f707ccc4b).

## DejaVu font notice

From Matplotlib’s `LICENSE_DEJAVU`, with trailing whitespace removed.

```text
Fonts are (c) Bitstream (see below). DejaVu changes are in public domain.
Glyphs imported from Arev fonts are (c) Tavmjong Bah (see below)

Bitstream Vera Fonts Copyright
------------------------------

Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Bitstream Vera is
a trademark of Bitstream, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of the fonts accompanying this license ("Fonts") and associated
documentation files (the "Font Software"), to reproduce and distribute the
Font Software, including without limitation the rights to use, copy, merge,
publish, distribute, and/or sell copies of the Font Software, and to permit
persons to whom the Font Software is furnished to do so, subject to the
following conditions:

The above copyright and trademark notices and this permission notice shall
be included in all copies of one or more of the Font Software typefaces.

The Font Software may be modified, altered, or added to, and in particular
the designs of glyphs or characters in the Fonts may be modified and
additional glyphs or characters may be added to the Fonts, only if the fonts
are renamed to names not containing either the words "Bitstream" or the word
"Vera".

This License becomes null and void to the extent applicable to Fonts or Font
Software that has been modified and is distributed under the "Bitstream
Vera" names.

The Font Software may be sold as part of a larger software package but no
copy of one or more of the Font Software typefaces may be sold by itself.

THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF COPYRIGHT, PATENT,
TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL BITSTREAM OR THE GNOME
FOUNDATION BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, INCLUDING
ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL DAMAGES,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF
THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM OTHER DEALINGS IN THE
FONT SOFTWARE.

Except as contained in this notice, the names of Gnome, the Gnome
Foundation, and Bitstream Inc., shall not be used in advertising or
otherwise to promote the sale, use or other dealings in this Font Software
without prior written authorization from the Gnome Foundation or Bitstream
Inc., respectively. For further information, contact: fonts at gnome dot
org.

Arev Fonts Copyright
------------------------------

Copyright (c) 2006 by Tavmjong Bah. All Rights Reserved.

Permission is hereby granted, free of charge, to any person obtaining
a copy of the fonts accompanying this license ("Fonts") and
associated documentation files (the "Font Software"), to reproduce
and distribute the modifications to the Bitstream Vera Font Software,
including without limitation the rights to use, copy, merge, publish,
distribute, and/or sell copies of the Font Software, and to permit
persons to whom the Font Software is furnished to do so, subject to
the following conditions:

The above copyright and trademark notices and this permission notice
shall be included in all copies of one or more of the Font Software
typefaces.

The Font Software may be modified, altered, or added to, and in
particular the designs of glyphs or characters in the Fonts may be
modified and additional glyphs or characters may be added to the
Fonts, only if the fonts are renamed to names not containing either
the words "Tavmjong Bah" or the word "Arev".

This License becomes null and void to the extent applicable to Fonts
or Font Software that has been modified and is distributed under the
"Tavmjong Bah Arev" names.

The Font Software may be sold as part of a larger software package but
no copy of one or more of the Font Software typefaces may be sold by
itself.

THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL
TAVMJONG BAH BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.

Except as contained in this notice, the name of Tavmjong Bah shall not
be used in advertising or otherwise to promote the sale, use or other
dealings in this Font Software without prior written authorization
from Tavmjong Bah. For further information, contact: tavmjong @ free
. fr.

$Id: LICENSE 2133 2007-11-28 02:46:28Z lechimp $

```
