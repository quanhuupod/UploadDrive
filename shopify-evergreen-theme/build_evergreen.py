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

# ---- Wanderprints-style look: orange buttons, deep navy, warm off-white + peach, Poppins / Source Serif 4
ORANGE, DEEP_NAVY, NAVY_2 = '#E5713A', '#0A1C39', '#172D4A'
st = load_json(os.path.join(OUT, 'config/settings_data.json'))
st['current'].update({'color_primary': ORANGE, 'color_sale': ORANGE, 'color_secondary': DEEP_NAVY,
                      'color_heading': DEEP_NAVY, 'color_accent': '#FFC500', 'color_text': '#171717',
                      'color_background': '#FCFBF9', 'color_background_alt': '#FFF3E7'})
save_json('config/settings_data.json', st)
idx = load_json(os.path.join(OUT, 'templates/index.json'))
idx['sections']['hero']['settings'].update({'bg_color': DEEP_NAVY, 'bg_color_2': NAVY_2})
save_json('templates/index.json', idx)
hg = load_json(os.path.join(OUT, 'sections/header-group.json'))
hg['sections']['announcement']['settings']['bg'] = DEEP_NAVY
save_json('sections/header-group.json', hg)

def edit_out(rel, pairs, src=None):
    path = os.path.join(OUT, rel)
    s = open(path if os.path.exists(path) and src is None else os.path.join(SRC, rel)).read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, a[:60])
        s = s.replace(a, b)
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w').write(s)
edit_out('assets/theme.css', [('.eyebrow { font-family: var(--f-script); font-size: clamp(26px, 3vw, 34px); color: var(--c-primary); line-height: 1; margin: 0 0 6px; }',
                               '.eyebrow { font-family: var(--f-body); font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--c-primary); line-height: 1.3; margin: 0 0 8px; }')])
edit_out('layout/theme.liquid', [('family=Inter:wght@400;500;600;700;800&family=Playfair+Display:wght@700;800;900&family=Great+Vibes&display=swap',
                                  'family=Poppins:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600;8..60,700;8..60,800&display=swap')], src=True)
edit_out('snippets/css-variables.liquid', [("--f-heading: 'Playfair Display', Georgia, 'Times New Roman', serif;", "--f-heading: 'Source Serif 4', Georgia, 'Times New Roman', serif;"),
                                           ("--f-body: 'Inter', -apple-system,", "--f-body: 'Poppins', -apple-system,")], src=True)
print('wanderprints look done')

# ---- brand red that was fixed in the Teeinblue / Customily styles now follows the theme's primary colour
# (error red for missing fields stays red on purpose)
def edit_out_all(rel, pairs):
    path = os.path.join(OUT, rel); s = open(path).read()
    for a, b, n in pairs:
        assert s.count(a) == n, (rel, a, s.count(a)); s = s.replace(a, b)
    open(path, 'w').write(s)
edit_out_all('snippets/teeinblue-bridge.liquid', [
    ('--tee-primary-color: #C8102E;', '--tee-primary-color: var(--c-primary);', 1),
    ('--tee-primary-darken-color: #a50d25;', '--tee-primary-darken-color: var(--c-primary-dark);', 1),
    ('--tee-primary-lighten-color: #e0475e;', '--tee-primary-lighten-color: var(--c-primary);', 1),
    ('--tee-preview-button-text-color: #C8102E;', '--tee-preview-button-text-color: var(--c-primary);', 1),
    ('--tee-atc-bg-color: #C8102E;', '--tee-atc-bg-color: var(--c-primary);', 1),
    ('.sj-prev__atc:hover { background: #a50d25; }', '.sj-prev__atc:hover { background: var(--c-primary-dark); }', 1)])
edit_out_all('snippets/customily-bridge.liquid', [
    ('color: #C8102E !important; border: 1.5px solid #C8102E !important;', 'color: var(--c-primary) !important; border: 1.5px solid var(--c-primary) !important;', 1),
    ('.sj-clp-atc:hover { background: #a50d25; }', '.sj-clp-atc:hover { background: var(--c-primary-dark); }', 1),
    ('background: linear-gradient(90deg, #C8102E, #E0A93B);', 'background: linear-gradient(90deg, var(--c-primary), var(--c-accent));', 1)])
print('brand colour vars done')

# ---- prices in deep navy like Wanderprints (the Save badge stays orange); "please select" / missing-option
#      messages keep a clear error red instead of following the price colour
st = load_json(os.path.join(OUT, 'config/settings_data.json'))
st['current']['color_sale'] = DEEP_NAVY
save_json('config/settings_data.json', st)
edit_out_all('assets/theme.css', [('var(--c-sale, #c8102e)', '#DC2626', 3)])
print('navy prices done')

# ---- buttons like Wanderprints (7 points)
BTN_CSS = '''
/* ===== Evergreen: Wanderprints-style buttons ===== */
/* 1. lighter, flat buttons: medium weight, 16px, no lift / glow / shine */
.btn { font-weight: 500; font-size: 16px; letter-spacing: 0; }
.btn--lg { font-size: 16px; padding: 14px 28px; }
.btn:hover { transform: none; box-shadow: none; }
.btn--shine::after { display: none; }
/* 3. "Shop all" buttons are orange, not navy */
.featured__more .btn--secondary { --btn-bg: var(--c-primary); }
.featured__more .btn--secondary:hover { --btn-bg: var(--c-primary-dark); }
/* 6. price on the product page in orange (product cards keep navy) */
.product__price .price__current, .product__price .price__current.is-sale { color: var(--c-primary); }
/* 4. bigger Add to Cart + quantity (56px) and Preview (48px) */
#teeinblue-form .tee-btn--atc, #customily-cart-btn, .customily-product-form [name="add"] {
  min-height: 56px !important; height: 56px !important; font-size: 16px !important; font-weight: 600 !important; border-radius: 999px !important; }
#teeinblue-form .tee-quantity-group { height: 56px; border-radius: 999px; overflow: hidden; }
#teeinblue-form .tee-quantity-handle, #teeinblue-form .tee-quantity-input { height: 54px !important; }
#teeinblue-form .tee-btn--preview { min-height: 48px !important; height: 48px !important; font-size: 16px !important; font-weight: 600 !important; }
@media (max-width: 749px) {
  /* 2. on phones buttons fit their text and sit centred (Add to Cart stays wide) */
  .hero__ctas .btn, .iwt .btn { width: auto; }
  .iwt .btn { align-self: center; }
}
'''
s = open(os.path.join(OUT, 'assets/theme.css')).read()
if 'Evergreen: Wanderprints-style buttons' not in s:
    open(os.path.join(OUT, 'assets/theme.css'), 'w').write(s.rstrip('\n') + '\n' + BTN_CSS)
# 5. size options: normal case, medium-bold, 1px border, 8px corners; selected = navy border
edit_out('sections/main-product.liquid', [
    ("#shopify-section-{{ section.id }} .pill { border-radius: 10px; min-height: 46px; padding: 8px 14px; border-width: 2px; font-size: 14px; font-weight: 700; text-transform: uppercase; letter-spacing: .02em; }",
     "#shopify-section-{{ section.id }} .pill { border-radius: 8px; min-height: 46px; padding: 8px 16px; border-width: 1px; font-size: 15px; font-weight: 600; text-transform: none; letter-spacing: 0; }")], src=True)
# 7. one button in the home banner, like Wanderprints
idx = load_json(os.path.join(OUT, 'templates/index.json'))
idx['sections']['hero']['settings']['btn2_label'] = ''
save_json('templates/index.json', idx)
print('buttons done')

# ---- SEO (same as the Christmas theme): store brand in structured data, share image, alt texts
import shutil
for rel in ['snippets/meta-tags.liquid', 'snippets/product-card.liquid', 'config/settings_schema.json']:
    os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True)
    shutil.copyfile(os.path.join(SRC, rel), os.path.join(OUT, rel))
st = load_json(os.path.join(OUT, 'config/settings_data.json'))
st['current']['share_image'] = 'shopify://shop_images/snowyjoy-favicon.png'
save_json('config/settings_data.json', st)
print('seo done')
