"""Build the after-Christmas ("evergreen") versions of the SnowyJoy theme files.
Reads the Christmas theme in shopify-christmas-theme/ and writes only the changed
files to shopify-evergreen-theme/ (same paths)."""
import json, os, sys
SRC = '/home/user/UploadDrive/shopify-christmas-theme'
OUT = '/home/user/UploadDrive/shopify-evergreen-theme'
LIVE = sys.argv[1]  # folder with live copies of settings_data.json and cart.json

HEADER = open(os.path.join(SRC, 'templates/index.json')).read().split('{', 1)[0]

def load_json(path):
    s = open(path).read()
    return json.loads(s[s.index('{'):])

def save_json(rel, data):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write(HEADER + json.dumps(data, indent=2, ensure_ascii=False) + '\n')

def text_edit(rel, pairs):
    s = open(os.path.join(SRC, rel)).read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, a[:60])
        s = s.replace(a, b)
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write(s)

# ---- global settings (from the live theme, so theme-editor changes are kept)
st = load_json(os.path.join(LIVE, 'settings_data.json'))
c = st['current']
c.update({
    'snow_enabled': False,
    'xmas_cutoff': '', 'xmas_cutoff_label': '',
    'intl_cutoff': '', 'intl_cutoff_label': '',
    'cart_upsell_collection': 'best-sellers',
    'cart_upsell_heading': 'You may also like',
})
save_json('config/settings_data.json', st)

# ---- cart page recommendations (live copy)
cart = load_json(os.path.join(LIVE, 'cart.json'))
cart['sections']['recs']['settings'].update({
    'eyebrow': 'You may also like', 'heading': 'Customer Favorites', 'collection': 'best-sellers'})
save_json('templates/cart.json', cart)

# ---- home page
idx = load_json(os.path.join(SRC, 'templates/index.json'))
S = idx['sections']
S['hero']['settings'].update({
    'eyebrow': 'Personalized gifts for every occasion',
    'text': '<p>Custom shirts, mugs, blankets & more — designed by you, made to order and delivered to their door.</p>',
    'btn1_label': 'Shop Personalized Gifts',
    'show_countdown': False,
})
tiles = S['categories']['blocks']
for b in tiles.values():
    cap = b['settings'].get('caption', '')
    b['settings']['caption'] = {'Cozy & festive': 'Soft & comfy', 'Snuggle season': 'Cozy all year',
                                'Deck the halls': 'Make it home'}.get(cap, cap)
S['bestsellers']['settings']['heading'] = 'Best-Selling Personalized Gifts'
S['cutoff']['disabled'] = True
S['ornaments']['settings']['heading'] = 'Personalized Gifts for Everyone'
for b in S['how']['blocks'].values():
    if b['settings'].get('icon') == 'tree':
        b['settings']['icon'] = 'gift'
    if b['settings'].get('text') == 'Browse festive designs for everyone on your list.':
        b['settings']['text'] = 'Browse designs for everyone you love.'
faq = S['faq']
for bid in list(faq['block_order']):
    q = faq['blocks'][bid]['settings'].get('question', '')
    if 'Christmas' in q:
        faq['block_order'].remove(bid); del faq['blocks'][bid]
save_json('templates/index.json', idx)

# ---- contact page FAQ
ct = load_json(os.path.join(SRC, 'templates/page.contact.json'))
f = ct['sections']['faq']
for bid in list(f['block_order']):
    if 'Christmas' in f['blocks'][bid]['settings'].get('question', ''):
        f['block_order'].remove(bid); del f['blocks'][bid]
save_json('templates/page.contact.json', ct)

# ---- product page badge
pr = load_json(os.path.join(SRC, 'templates/product.json'))
pr['sections']['main']['blocks']['badges']['settings']['text'] = '✨ Made to Order'
save_json('templates/product.json', pr)

# ---- header / footer groups
hg = load_json(os.path.join(SRC, 'sections/header-group.json'))
hg['sections']['announcement']['blocks']['msg2']['settings']['text'] = '🚚 Tracked US shipping on every order'
save_json('sections/header-group.json', hg)
fg = load_json(os.path.join(SRC, 'sections/footer-group.json'))
ab = fg['sections']['footer']['blocks']['about']['settings']
ab['text'] = ab['text'].replace('one-of-a-kind holiday gifts', 'one-of-a-kind gifts')
save_json('sections/footer-group.json', fg)

# ---- Liquid wording
empty_old = "Santa's sleigh is waiting! Find the perfect gift for everyone on your list."
empty_new = "Find the perfect personalized gift for someone you love."
text_edit('sections/cart-drawer.liquid', [(empty_old, empty_new), ('Shop Christmas Gifts', 'Shop Gifts')])
text_edit('sections/main-cart.liquid', [(empty_old, empty_new), ('Shop Christmas Gifts', 'Shop Gifts'),
                                        ('placeholder="Merry Christmas! Love, …"', 'placeholder="Happy birthday! Love, …"')])
text_edit('sections/main-404.liquid', [('Oh, snowballs!', 'Oops!'),
                                       ('This page wandered off to the North Pole', "We couldn't find that page"),
                                       ('Shop Christmas Gifts', 'Shop Gifts')])
text_edit('sections/announcement-bar.liquid', [('<div class="candy-stripe" aria-hidden="true"></div>\n', '')])
text_edit('templates/customers/register.liquid', [('exclusive holiday deals', 'exclusive deals'),
                                                  ('Email me holiday deals & new designs', 'Email me deals & new designs')])
text_edit('templates/gift_card.liquid', [('Merry Christmas!', "Here's your gift card!")])
text_edit('snippets/placeholder-card.liquid', [("'Personalized Christmas Gift'", "'Personalized Gift'")])
print('done')
# footer: no Christmas-tree skyline, gift icon by the shop name
text_edit('sections/footer.liquid', [('  <div class="footer__trees" aria-hidden="true"></div>\n', ''),
                                     ("{% render 'icon', name: 'tree', px: 26 %}", "{% render 'icon', name: 'gift', px: 26 %}")])
print('footer done')

# ---- colour palette: logo red + navy instead of Christmas red + green
NAVY, NAVY_DARK = '#1F2A44', '#141C30'
st = load_json(os.path.join(OUT, 'config/settings_data.json'))
st['current'].update({'color_secondary': NAVY, 'color_heading': NAVY, 'color_background_alt': '#F3F4F7'})
save_json('config/settings_data.json', st)
idx = load_json(os.path.join(OUT, 'templates/index.json'))
idx['sections']['hero']['settings'].update({'bg_color': NAVY, 'bg_color_2': NAVY_DARK})
save_json('templates/index.json', idx)
hg = load_json(os.path.join(OUT, 'sections/header-group.json'))
hg['sections']['announcement']['settings']['bg'] = NAVY
save_json('sections/header-group.json', hg)

def recolor(rel, pairs):
    s = open(os.path.join(SRC, rel)).read()
    for a, b, n in pairs:
        assert s.count(a) == n, (rel, a, s.count(a))
        s = s.replace(a, b)
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write(s)
# fixed greens now follow the theme colours
recolor('assets/theme.css', [('.footer { position: relative; background: #0b2a1b;', '.footer { position: relative; background: var(--c-heading);', 1),
                             ('var(--c-secondary, #0F4D2E)', 'var(--c-secondary)', 2)])
recolor('snippets/teeinblue-bridge.liquid', [('#0F4D2E', 'var(--c-secondary)', 7), ('#0b3a22', 'var(--c-secondary-dark)', 2),
                                             ('var(--c-heading, #12301F)', 'var(--c-heading)', 1)])
recolor('snippets/customily-bridge.liquid', [('#0F4D2E', 'var(--c-secondary)', 2), ('var(--c-heading, #12301F)', 'var(--c-heading)', 1)])
print('palette done')
