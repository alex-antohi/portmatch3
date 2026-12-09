"""Unit tests of the v1 modules ported by W1b (v1 gen/auto/test_auto.py classes Beads17m, Beads19m, Beads21m and the pack-free Slots test; they test map_attrs,
classify_role, make_config). Only imports changed. The wheel / 3dprint classes (pack `auto`) stay in v1: v2 has only the craft pack."""
import json, sys, tempfile, unittest
from pathlib import Path
from portmatch.build import common, map_attrs, make_config, make_data, classify_role
from portmatch.build.common import AutoError

class Slots(unittest.TestCase):
    def test_a_role_with_one_product_gives_no_slots(self):   # v20.4 (L124): 12b (car bulbs): ONE cable read as a wheel adapter put three wheel questions on the home page
        pass
        P = [{'r': 'wheel_adapter'}] + [{'r': 'car_part'}] * 63 + [{'r': 'uncertain'}] * 50
        pr = make_config.present_roles({'P': P, 'ROLE': {'wheel_adapter': 'a', 'car_part': 'b', 'uncertain': 'c'}})
        self.assertNotIn('wheel_adapter', pr); self.assertIn('car_part', pr); self.assertNotIn('uncertain', pr)
        P = [{'r': 'wheel_adapter'}] * 3 + [{'r': 'car_part'}] * 5
        self.assertIn('wheel_adapter', make_config.present_roles({'P': P, 'ROLE': {}}))   # 3 products are a real section of the shop

class Beads17m(unittest.TestCase):   # round 1 of the beads market 
    def test_a_leading_zero_number_is_never_read_as_its_digits(self):   # class N7m: «gaura 07mm» was read 7 mm: «Se potrivește» for a 1 mm cord in a 0,7 mm hole
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        row = {'id': '1', 'title': 'Sirag de perle din sticla ivoire- cca.199 buc,4 mm, gaura 07mm', 'desc': '', 'spec': {}}
        sp, prov, conf, notes = map_attrs.map_row(row, 'bead', syn)
        self.assertNotIn('hole_mm', sp)   # neither 7 mm nor a guessed 0,7 mm: unknown, and a question for the shop admin
        self.assertTrue(any(n[1] == 'ambiguous_number' for n in notes), notes)
        row = {'id': '2', 'title': 'Sfere din Labradorit- cca 10 buc, 4 mm, gaura 0.7 mm', 'desc': '', 'spec': {}}
        self.assertEqual(map_attrs.map_row(row, 'bead', syn)[0]['hole_mm']['mm'], 0.7)   # a written separator is read as always
        row = {'id': '3', 'title': 'Margele', 'desc': '', 'spec': {'Gaura': '07 mm'}}
        self.assertNotIn('hole_mm', map_attrs.map_row(row, 'bead', syn)[0])   # the bare number of a spec value too

    def test_the_ambiguous_number_is_an_item_for_review(self):   # N7m early detection: the build reports it at the first build
        pass
        pack = common.load_pack('craft')
        rows = [{'id': str(i), 'title': 'Perle sticla nr. %d, 4 mm, gaura 07mm' % i, 'desc': '', 'spec': {}, 'categories': []} for i in range(3)]
        _, review = map_attrs.map_all(rows, pack, {r['id']: 'bead' for r in rows})
        it = [x for x in review if x['kind'] == 'uncertain_value' and x['attr'] == 'hole_mm:ambiguous_number']
        self.assertTrue(it and it[0]['products'] == 3, review)

class Beads19m(unittest.TestCase):   # round 2 of the beads market (PrestaShop): 20 of 52, «nu știm» ours 53.8%
    def test_an_abbreviation_does_not_end_the_sentence(self):   # class N15m: «Dimensiune orificiu: aprox. 1,5 mm.» was cut at «aprox.»: the hole on the page was never read
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        for d, v in [('Dimensiuni: 5 mm. Dimensiune orificiu: aprox. 1,5 mm. Pretul este pentru 12 bucati.', 1.5),
                     ('Lungime: cca. 2 cm. Gaura: cca. 1 mm. Culoare: argintiu.', 1.0)]:
            sp = map_attrs.map_row({'id': '1', 'title': 'Spacer metal 5 mm', 'desc': d, 'spec': {}}, 'bead', syn)[0]
            self.assertEqual((sp.get('hole_mm') or {}).get('mm'), v, d)

    def test_the_hole_words_of_the_shop_are_read(self):   # class N15m: «orificii», «orificiul masoara», «orificiu cristal», «diametrul interior» (a seed bead)
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        for d, v in [('Dimensiuni: 5 x 5 x 1,9 mm. Dimensiune orificii: 0,8 mm). Pretul este pentru 5 g.', 0.8),
                     ('Perle rotunde din cristal Aurora. Dimensiune: 4 mm. Orificiul masoara aprox. 0,8 mm. Culoare: Rose Peach.', 0.8),
                     ('Dimensiune: 6 x 5,7 mm. Culoare: Rose Opal. Dimensiune orificiu cristal: aprox. 1,2 mm. Pretul este pentru 10 bucati.', 1.2),
                     ('Marime 11/0 (aprox. 1,6 mm). De forma cilindrica. Diametrul interior: aprox. 0,8 mm. Culoare: Gold.', 0.8)]:
            sp = map_attrs.map_row({'id': '1', 'title': 'Margele', 'desc': d, 'spec': {}}, 'seed_bead', syn)[0]
            self.assertEqual((sp.get('hole_mm') or {}).get('mm'), v, d)
        sp = map_attrs.map_row({'id': '2', 'title': 'Margele', 'desc': 'Orificiu 10 x 3 mm.', 'spec': {}}, 'bead', syn)[0]
        self.assertNotIn('hole_mm', sp)   # a slot is still not a hole figure

    def test_a_half_drilled_bead_has_no_through_hole(self):   # class N11m: «semigaurite 8 mm» was read as «gaurite 8 mm»: «Se potrivește» for a 1 mm cord
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        row = {'id': '1', 'title': 'Perle Swarovski Rotunde semigaurite 8 mm - Powder Rose', 'desc': 'Perle semigaurite, orificiu 1 mm.', 'spec': {}}
        sp, _, _, notes = map_attrs.map_row(row, 'bead', syn)
        self.assertNotIn('hole_mm', sp)   # the hole does not go through: no cord passes; never «Se potrivește»
        self.assertTrue(any(n[1] == 'half_drilled' for n in notes), notes)

    def test_the_half_drilled_bead_is_an_item_for_review(self):   # N11m early detection
        pass
        pack = common.load_pack('craft')
        rows = [{'id': str(i), 'title': 'Perle semigaurite %d mm' % (6 + i), 'desc': '', 'spec': {}, 'categories': []} for i in range(3)]
        _, review = map_attrs.map_all(rows, pack, {r['id']: 'bead' for r in rows})
        it = [x for x in review if x['kind'] == 'uncertain_value' and x['attr'] == 'hole_mm:half_drilled']
        self.assertTrue(it and it[0]['products'] == 3, review)

    def test_a_page_that_says_no_hole_is_read(self):   # class N10m: «nu are gauri si nu poate fi insirat», «semigaurite» -> the port no_through_hole (then the rule blocks)
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        for role, title, d in [('jewelry_blank', 'Rivoli Aurora 12 mm - Silk', 'Cristal Aurora - Rivoli. Diametru: 12 mm. Cristalul nu are gauri si nu poate fi insirat.'),
                               ('bead', 'Perle Swarovski Rotunde semigaurite 8 mm', 'Perle semigaurite.')]:
            sp = map_attrs.map_row({'id': '1', 'title': title, 'desc': d, 'spec': {}}, role, syn)[0]
            self.assertEqual((sp.get('no_through_hole') or {}).get('k'), 'da', title)
        sp = map_attrs.map_row({'id': '2', 'title': 'Perle Aurora 4 mm', 'desc': 'Orificiul masoara aprox. 0,8 mm.', 'spec': {}}, 'bead', syn)[0]
        self.assertNotIn('no_through_hole', sp)

    def test_english_trade_titles_and_maker_threads_get_their_role(self):   # classes N9m (trade names in English) and N8m (a maker word gives `seed_bead` to its threads)
        pass
        pack = common.load_pack('craft')
        rows = [('Fire polish 4 mm - Negru Picasso', ['Fire polish', '4 mm'], 'bead'), ('Kheops par Puca - Opaque White', ['Les Perles par Puca', 'Kheops par Puca'], 'bead'),
                ('Crescent - Opaque Lust Champagne', ['Czech Mates', 'Crescent'], 'bead'), ('Round Ball 4 mm - Sat Met Niagara', ['Sticla Presata Cehia', 'Rotunde - Ovale'], 'bead'),
                ('Classic Drop 13 x 6,5 mm - Crystal AB', ['Preciosa Crystals', 'Pendants'], 'pendant'),
                ('Ata TOHO One-G - Orange', ['Ace, ata, sarma', 'TOHO'], 'cord'), ('Miyuki Elastic Beading Cord 0,6 - 0,8 mm - Clear', ['Ace, ata, sarma', 'Miyuki'], 'elastic_cord'),
                ('Illusion Cord 0,25 mm - Clear, rola 50m', ['Ace, ata, sarma', 'Illusion Cord'], 'cord'), ('Knot-it Waxed Brazilian Cord - Evergreen', ['Ace, ata, sarma', 'Knot-It'], 'cord'),
                ('Miyuki Delica 11/0 - Gold', ['Miyuki', 'Delica 11/0'], 'seed_bead')]
        for title, cats, want in rows:
            got = classify_role.classify_row({'id': '1', 'title': title, 'categories': cats, 'spec': {}, 'desc': ''}, pack['role_rules'])[0]
            self.assertEqual(got, want, title)
        got = classify_role.classify_row({'id': '1', 'title': 'Lacrima Aurora 18 x 13 mm - Jet', 'categories': ['Aurora Crystals', 'Lacrima 4320'], 'spec': {},
                                          'desc': 'Cristal Aurora. Cristalul nu are gauri si nu poate fi insirat.'}, pack['role_rules'])[0]
        self.assertEqual(got, 'jewelry_blank')   # the page says it has no hole: a stone for a setting

    def test_the_eye_of_a_clasp_is_read(self):   # class N17m: «Dimensiune ochiuri: aprox. 2 mm»
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        sp = map_attrs.map_row({'id': '1', 'title': 'Inchizatoare Push Pull - Argintie', 'desc': 'Inchizatoare metalica de tip push pull. Dimensiuni: 22 mm (inchisa) x 20 mm (latime). Dimensiune ochiuri: aprox. 2 mm. Culoare: argintie.', 'spec': {}}, 'jewelry_clasp', syn)[0]
        self.assertEqual((sp.get('attach_id_mm') or {}).get('mm'), 2.0)
        sp = map_attrs.map_row({'id': '2', 'title': 'Inchizatoare carabina 12 mm', 'desc': 'Dimensiune: 12 mm.', 'spec': {}}, 'jewelry_clasp', syn)[0]
        self.assertNotIn('attach_id_mm', sp)   # the clasp size is not its eye

    def test_the_inner_size_and_the_cord_thickness_after_aprox(self):   # class N15m again: «Orificiu interior de aprox. 0,6 mm» (crimp tube), «Grosime: aprox. 0,90 mm» (cord)
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        sp = map_attrs.map_row({'id': '1', 'title': 'Crimp tubes 1,5 mm - Aurii', 'desc': 'Crimpi metalici tubulari de 1,5x 1,5 mm, aurii. Orificiu interior de aprox. 0,6 mm. Pretul este pentru o punga.', 'spec': {}}, 'crimp_end', syn)[0]
        self.assertEqual((sp.get('inner_diameter_mm') or {}).get('mm'), 0.6)
        sp = map_attrs.map_row({'id': '2', 'title': 'Knot-it Waxed Brazilian Cord - Evergreen', 'desc': 'Snurul Knot-it este realizat din 2 fire poliester, cerate. Grosime: aprox. 0,90 mm. Lungime: 5 m.', 'spec': {}}, 'cord', syn)[0]
        self.assertEqual((sp.get('thickness_mm') or {}).get('mm'), 0.9)

class Beads21m(unittest.TestCase):   # round 3 of the beads market (plain HTML)
    def test_a_headpin_written_length_first(self):   # class N26m: «dimensiune totala ac: 40x0.8mm» (length x wire), h49
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        for d, v in [('Ace cu cap cristal Swarovski, dimensiune cristal 3.5mm, argint 925, dimensiune totala ac: 40x0.8mm. Pretul este pentru 1 bucata.', 0.8),
                     ('Ace cu bucla, argint 925, lungime: 20mm, grosime: 0.7mm.', 0.7), ('Ace cu cap, 0,6 x 50 mm.', 0.6)]:
            sp = map_attrs.map_row({'id': '1', 'title': 'Ace cu cap, argint 925, 40mm - x1', 'desc': d, 'spec': {}}, 'headpin', syn)[0]
            self.assertEqual((sp.get('headpin_d') or {}).get('mm'), v, d)
        sp = map_attrs.map_row({'id': '2', 'title': 'Ace rivoli, argint 925, 30mm - x2', 'desc': 'Ace cu palarie, lungime: 30mm, diametru cap: 6mm.', 'spec': {}}, 'headpin', syn)[0]
        self.assertNotIn('headpin_d', sp)   # the head is not the wire

    def test_a_loose_stone_has_no_through_hole_but_its_pendant_has(self):   # class N21m: a cabochon / rivoli / hotfix is not strung (h54, h55); «pandantiv rivoli» has a loop
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        for title, d in [('Preciosa, cabochon perla cristal, light grey, 3mm - x4', 'Cabochon turnat, dimensiune: 3mm.'), ('Ideal crystals, rivoli, ruby, 14mm - x2', 'Element Ideal 1122, forma: rivoli, compatibil cu bazele.'),
                         ('Swarovski, hotfix, ss12, sapphire, 3mm - x20', 'Element Swarovski hot fix 2078, rhinestone plat.')]:
            sp = map_attrs.map_row({'id': '1', 'title': title, 'desc': d, 'spec': {}}, 'jewelry_blank', syn)[0]
            self.assertEqual((sp.get('no_through_hole') or {}).get('k'), 'da', title)
        sp = map_attrs.map_row({'id': '2', 'title': 'Swarovski, pandantiv rivoli, Citrus green, 8mm - x4', 'desc': 'Pandantiv rivoli cu agatatoare.', 'spec': {}}, 'pendant', syn)[0]
        self.assertNotIn('no_through_hole', sp)   # the stone words count only for a loose stone (role-scoped enum values, `enum_by_role`)
        sp = map_attrs.map_row({'id': '3', 'title': 'Baza pandantiv placat cu rodiu pt Swarovski rivoli 1122 de 12mm', 'desc': 'Baza pentru rivoli.', 'spec': {}}, 'jewelry_blank', syn)[0]
        self.assertNotIn('no_through_hole', sp)   # a setting FOR a stone is not the stone

    def test_the_hole_words_of_21m_are_read(self):   # class N15m (21m forms): «interior: 4.45mm», «interior 0.8mm», «diametru perforatie: 10mm», «diametru orificiu prindere: 3.5mm», «marime orificii prindere: 1mm»
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        for role, d, v in [('bead', 'Element Swarovski, margele becharmed, dimensiune: 12mm, interior: 4.45mm.', 4.45),
                           ('bead', 'Margele decor din argint 925 placat cu aur, marime: 3x2.5mm, interior 0.8mm. Pretul se refera la 10 bucati.', 0.8),
                           ('bead', 'Margea forma: disc perforat, diametru: 40mm, diametru perforatie: 10mm. Pretul este pentru 1 bucata.', 10.0),
                           ('pendant', 'Pandantiv inima, dimensiune: 18mm, diametru orificiu prindere: 3.5mm.', 3.5),
                           ('connector', 'Link floare, dimensiune: 16x9mm, marime orificii prindere: 1mm.', 1.0)]:
            sp = map_attrs.map_row({'id': '1', 'title': 'X', 'desc': d, 'spec': {}}, role, syn)[0]
            self.assertEqual((sp.get('hole_mm') or {}).get('mm'), v, d)
        sp = map_attrs.map_row({'id': '2', 'title': 'Margele disc', 'desc': 'Disc, dimensiune exterior: 30mm, latime 5mm.', 'spec': {}}, 'bead', syn)[0]
        self.assertNotIn('hole_mm', sp)   # «exterior» is the outer size

    def test_stones_and_rings_are_not_beads(self):   # classes N21m (a stone with no hole: hotfix, rivoli, chaton, cabochon, fancy) and N24m (a ring: «interior» is a finger size)
        pass
        pack = common.load_pack('craft')
        cats = ['CRISTALE SWAROVSKI', 'Margele Swarovski']   # a category that gives `bead`
        for title, want in [('Swarovski, rhinestone HF ss16, majestic blue, 3.8mm - x20', 'jewelry_blank'), ('Swarovski, hotfix, ss12, sapphire, 3mm - x20', 'jewelry_blank'),
                            ('Ideal crystals, cabochon, beige, 3.8mm - x10', 'jewelry_blank'), ('Ideal crystals, fancy star, light colorado topaz, 10mm - x1', 'jewelry_blank'),
                            ('Preciosa navette, fancy chaton, black diamond, 10mm - x2', 'jewelry_blank'), ('Swarovski, rivoli, jet, 12mm - x1', 'jewelry_blank'),
                            ('Inel cu cristal 12mm, argint 925 placat cu aur, interior 17.6mm - x1', 'finished_jewelry'),
                            ('Baza inel argint 925, Swarovski fancy cub 4841 de 8mm', 'jewelry_blank'),
                            ('Swarovski, margele bicone, comet argent light, 8mm - x10', 'bead'), ('Swarovski, spacer, placat rodiu, aurore boreale, 9mm - x2', 'bead'),
                            ('Perle Ideal premium, coral, 4mm - x100', 'bead')]:
            got = classify_role.classify_row({'id': '1', 'title': title, 'categories': cats, 'spec': {}, 'desc': ''}, pack['role_rules'])[0]
            self.assertEqual(got, want, title)

    def test_a_pearl_with_one_hole_is_half_drilled(self):   # class N23m: «Perle Ideal cu un orificiu» = Ideal / Swarovski 5818, half-drilled: «dimensiune orificiu: 1mm» is a blind hole
        pass
        syn = common.load_pack('craft')['attr_synonyms']
        row = {'id': '1', 'title': 'Perle Ideal cu un orificiu, white, 12mm - x2', 'desc': 'Perle cristal Ideal 5818, prevazute cu un orificiu, dimensiune orificiu: 1mm.', 'spec': {}}
        sp, _, _, notes = map_attrs.map_row(row, 'bead', syn)
        self.assertNotIn('hole_mm', sp)
        self.assertTrue(any(n[1] == 'half_drilled' for n in notes), notes)
        self.assertEqual((sp.get('no_through_hole') or {}).get('k'), 'da', sp)
        for title, d in [('Perle Swarovski cu orificiu mare, white, 10mm', 'Perle cu orificiu mare, dimensiune orificiu: 2.5mm.'),
                         ('Pandantiv inima 12mm', 'Pandantiv cu un orificiu de prindere, diametru orificiu: 1.5mm.')]:
            sp = map_attrs.map_row({'id': '2', 'title': title, 'desc': d, 'spec': {}}, 'bead', syn)[0]
            self.assertNotEqual((sp.get('no_through_hole') or {}).get('k'), 'da', title)   # a large hole, or a pendant's hanging hole, goes through


if __name__ == '__main__':
    unittest.main(verbosity=2)
