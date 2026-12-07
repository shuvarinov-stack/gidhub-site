import unittest
import fitz
from print_layout import make_pdf,card_rect,W,H
class LayoutTest(unittest.TestCase):
    def test_quantity_and_duplex(self):
        source=fitz.open()
        page=source.new_page(width=90*72/25.4,height=50*72/25.4)
        page.draw_rect(page.rect,fill=(.9,.7,.3))
        raw=source.tobytes()
        source.close()
        both={'front':('pdf',raw,0),'back':('pdf',raw,0)}
        for qty,expected in [(1,2),(10,2),(11,4),(20,4),(21,6)]:
            with fitz.open(stream=make_pdf(both,qty),filetype='pdf') as d:
                self.assertEqual(len(d),expected)
                self.assertAlmostEqual(d[0].rect.width,W,places=3)
                self.assertAlmostEqual(d[0].rect.height,H,places=3)
        with fitz.open(stream=make_pdf({'back':both['back']},20,'back'),filetype='pdf') as d:
            self.assertEqual(len(d),2)
        self.assertAlmostEqual(card_rect(0,True).x0,card_rect(1).x0)
        self.assertAlmostEqual(card_rect(0,True,'short').y0,card_rect(8).y0)
if __name__=='__main__':unittest.main()
