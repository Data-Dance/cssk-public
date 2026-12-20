# Copyright 2026 Data Dance s.r.o.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import io

from PIL import Image
from reportlab.pdfgen import canvas

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged
from odoo.tools.pdf import PdfFileReader, PdfFileWriter

from odoo.addons.hr_expense.tests.common import TestExpenseCommon

REPORT = "hr_expense_original_receipts.action_report_original_receipts"


@tagged("post_install", "-at_install")
class TestOriginalReceipts(TestExpenseCommon):

    def _expense(self, name, date="2026-03-05", amount=12.3):
        return self.env["hr.expense"].create({
            "name": name,
            "date": date,
            "employee_id": self.expense_employee.id,
            "product_id": self.product_c.id,
            "total_amount_currency": amount,
        })

    def _attach(self, expense, name, raw, mimetype=None):
        return self.env["ir.attachment"].create({
            "name": name, "raw": raw, "res_model": "hr.expense", "res_id": expense.id,
            **({"mimetype": mimetype} if mimetype else {}),
        })

    @staticmethod
    def _pdf(*texts, size=(300, 400), rotate=0, password=None):
        packet = io.BytesIO()
        pdf = canvas.Canvas(packet, encrypt=password)
        for text in texts:
            pdf.setPageSize(size)
            pdf.setPageRotation(rotate)
            pdf.drawString(20, 200, text)
            pdf.showPage()
        pdf.save()
        return packet.getvalue()

    @staticmethod
    def _photo(size=(400, 300), orientation=None, fmt="JPEG", mode="RGB"):
        """Red on the left half, blue on the right, as the sensor stored it."""
        picture = Image.new(mode, size, "red")
        picture.paste(Image.new(mode, (size[0] // 2, size[1]), "blue"), (size[0] // 2, 0))
        output = io.BytesIO()
        exif = Image.Exif()
        if orientation:
            exif[0x0112] = orientation
        picture.save(output, format=fmt, exif=exif)
        return output.getvalue()

    def _print(self, expenses, user=None):
        report = self.env["ir.actions.report"].with_context(force_report_rendering=True)
        if user:
            report = report.with_user(user)
        content, kind = report._render_qweb_pdf(REPORT, expenses.ids)
        self.assertEqual(kind, "pdf")
        reader = PdfFileReader(io.BytesIO(content))
        return [reader.getPage(number) for number in range(reader.getNumPages())]

    @staticmethod
    def _text(page):
        return " ".join(page.extract_text().split())

    def test_order_headers_and_every_attachment(self):
        late = self._expense("Tankovanie Ľubochňa", "2026-03-20", 57.85)
        early = self._expense("Obed", "2026-03-02", 18.4)
        same_day = self._expense("Parkovanie", "2026-03-20", 3)
        self._attach(late, "fuel.pdf", self._pdf("FUEL-1", "FUEL-2"))
        self._attach(late, "slip.pdf", self._pdf("CARD-SLIP"))
        self._attach(early, "lunch.pdf", self._pdf("LUNCH"))
        self._attach(same_day, "parking.pdf", self._pdf("PARKING"))

        texts = [self._text(page) for page in self._print(same_day | late | early)]

        self.assertEqual(len(texts), 5)
        for text, expected in zip(texts, ("LUNCH", "FUEL-1", "FUEL-2", "CARD-SLIP", "PARKING")):
            self.assertIn(expected, text)
        self.assertIn("Obed", texts[0])
        self.assertIn("18.40", texts[0])
        self.assertIn("03/02/2026", texts[0])
        self.assertIn("Tankovanie Ľubochňa", texts[1])
        self.assertIn("file 1 of 2 · page 2 of 2", texts[2])
        self.assertIn("file 2 of 2", texts[3])
        self.assertNotIn("file", texts[4])

    def test_header_is_added_and_covers_nothing(self):
        expense = self._expense("Taxi")
        self._attach(expense, "taxi.pdf", self._pdf("TAXI"))
        [page] = self._print(expense)
        x0, y0, x1, y1 = (float(value) for value in page["/MediaBox"])
        self.assertEqual((x0, y0, x1), (0, 0, 300))
        self.assertGreater(y1, 400)

    def test_rotated_page_gets_the_header_on_its_visible_top(self):
        grown = {90: 0, 180: 1, 270: 2, 0: 3}  # the side of the box that moves
        for rotate, side in grown.items():
            with self.subTest(rotate=rotate):
                expense = self._expense(f"Scan {rotate}")
                raw = self._pdf("SCAN", rotate=rotate)
                source = PdfFileReader(io.BytesIO(raw)).getPage(0)["/MediaBox"]
                self._attach(expense, "scan.pdf", raw)
                [page] = self._print(expense)
                box = [float(value) for value in page["/MediaBox"]]
                moved = [i for i, (new, old) in enumerate(zip(box, map(float, source)))
                         if abs(new - old) > 0.01]
                self.assertEqual(moved, [side])
                self.assertIn(f"Scan {rotate}", self._text(page))

    def test_photo_is_turned_the_way_it_was_held(self):
        expense = self._expense("Photo")
        # Orientation 6: the sensor lay on its side, shown it is 300 x 400
        # with the stored left half on top.
        self._attach(expense, "phone.jpg", self._photo(orientation=6))
        [page] = self._print(expense)
        picture = page.images[0].image.convert("RGB")
        self.assertEqual(picture.size, (300, 400))
        self.assertGreater(picture.getpixel((150, 50))[0], 200)
        self.assertGreater(picture.getpixel((150, 350))[2], 200)
        width, height = float(page.mediabox.width), float(page.mediabox.height)
        self.assertGreater(height, width)

    def test_big_transparent_and_multipage_pictures(self):
        big = self._expense("Big", "2026-03-01")
        # Odoo shrinks an uploaded picture itself, unless told not to.
        self.env["ir.config_parameter"].sudo().set_param("base.image_autoresize_max_px", "0")
        self._attach(big, "big.jpg", self._photo((6000, 4000)))
        screenshot = self._expense("Screenshot", "2026-03-02")
        self._attach(screenshot, "shot.png", self._photo(fmt="PNG", mode="RGBA"))
        fax = self._expense("Fax", "2026-03-03")
        output = io.BytesIO()
        frames = [Image.new("L", (200, 300), shade) for shade in (0, 120, 250)]
        frames[0].save(output, format="TIFF", save_all=True, append_images=frames[1:])
        self._attach(fax, "fax.tiff", output.getvalue(), "image/tiff")
        pages = self._print(big | screenshot | fax)
        self.assertEqual(len(pages), 5)
        self.assertEqual(max(pages[0].images[0].image.size), 2400)
        self.assertIn("page 3 of 3", self._text(pages[4]))

    def test_what_cannot_be_printed_is_named_first(self):
        good = self._expense("Printed", "2026-03-09")
        self._attach(good, "good.pdf", self._pdf("GOOD"))
        bare = self._expense("No scan <yet> & co.", "2026-03-01")
        mixed = self._expense("Mixed", "2026-03-02")
        self._attach(mixed, "ok.pdf", self._pdf("MIXED-OK"))
        self._attach(mixed, "broken.pdf", b"%PDF-1.4 nothing here", "application/pdf")
        self._attach(mixed, "secret.pdf", self._pdf("SECRET", password="pw"))
        self._attach(mixed, "receipt.xml", b"<receipt/>")
        self._attach(mixed, "torn.jpg", self._photo()[:200], "image/jpeg")
        pages = [self._text(page) for page in self._print(good | bare | mixed)]
        self.assertEqual(len(pages), 3)
        notice = pages[0]
        self.assertIn("Not in this file (5)", notice)
        self.assertIn("No scan <yet> & co.", notice)
        for name in ("broken.pdf", "secret.pdf", "receipt.xml", "torn.jpg"):
            self.assertIn(name, notice)
        self.assertNotIn("ok.pdf", notice)
        self.assertIn("MIXED-OK", pages[1])
        self.assertIn("GOOD", pages[2])

    def test_foreign_receipt_shows_both_amounts(self):
        expense = self._expense("Üzemanyag Győr", amount=100)
        expense.currency_id = self.other_currency
        expense.total_amount_currency = 100
        expense.total_amount = 41.5
        self._attach(expense, "hu.pdf", self._pdf("HU"))
        [page] = self._print(expense)
        text = self._text(page)
        self.assertIn("Üzemanyag Győr", text)
        self.assertIn("100.00", text)
        self.assertRegex(text, r"\(\D*41\.50\D*\)")

    def test_nothing_attached_at_all(self):
        [page] = self._print(self._expense("Alone"))
        self.assertIn("Alone", self._text(page))

    def test_same_file_twice_is_printed_once(self):
        expense = self._expense("Twice")
        raw = self._pdf("ONCE")
        self._attach(expense, "a.pdf", raw)
        self._attach(expense, "b.pdf", raw)
        self.assertEqual(len(self._print(expense)), 1)

    def test_posted_expense_is_not_printed_twice(self):
        """Posting copies the file to the journal entry; the expense has one."""
        expense = self._expense("Posted")
        expense.payment_mode = "company_account"
        self._attach(expense, "posted.pdf", self._pdf("POSTED"))
        expense.action_submit()
        expense.action_approve()
        expense.action_post()
        self.assertTrue(expense.account_move_id.attachment_ids)
        self.assertEqual(len(self._print(expense)), 1)

    def test_rights_are_those_of_the_expenses(self):
        expense = self._expense("Private")
        self._attach(expense, "private.pdf", self._pdf("PRIVATE"))
        stranger = new_test_user(self.env, "receipt_stranger", groups="base.group_user",
                                 company_id=self.env.company.id)
        with self.assertRaises(AccessError):
            self._print(expense, stranger)
        self.assertEqual(len(self._print(expense, self.expense_user_employee)), 1)

    def test_other_expense_report_is_untouched(self):
        content, kind = self.env["ir.actions.report"]._render_qweb_pdf(
            "hr_expense.action_report_hr_expense", self._expense("Core").ids)
        self.assertEqual(kind, "html")
        self.assertIn(b"Core", content)

    def test_pdf_protected_against_changes_only(self):
        writer = PdfFileWriter()
        writer.addPage(PdfFileReader(io.BytesIO(self._pdf("READ-ONLY"))).getPage(0))
        writer.encrypt("", "owner")
        output = io.BytesIO()
        writer.write(output)
        expense = self._expense("Statement")
        self._attach(expense, "statement.pdf", output.getvalue())
        [page] = self._print(expense)
        self.assertIn("READ-ONLY", self._text(page))
