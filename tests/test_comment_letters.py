import unittest

from experiment.comment_letters.comments import count_comments, split_comments

LETTER = """       Re: Example, Inc.
           Form 10-K for the fiscal year ended December 31, 2024
Dear Jane Doe:

       We have limited our review of your filing to the financial statements and related
disclosures and have the following comments.

Form 10-K for the fiscal year ended December 31, 2024
12. Income Taxes, page 81

1.     We note discrete items include a tax benefit of $62.1 million. Please explain
       to us the events that triggered these benefits.
17. Revenues, page 90

2.     Please tell us how you considered the disclosure requirements of ASC 606
       for variable consideration.
 April 7, 2025
Page 2
3.     Please tell us how you selected the categories used to disaggregate revenues.

       We remind you that the company and its management are responsible for the accuracy
and adequacy of their disclosures.
1.     This line follows the closing paragraph and is not a comment.
"""


class SplitCommentsTest(unittest.TestCase):
    def test_note_headings_are_not_counted(self):
        self.assertEqual(count_comments(LETTER), 3)

    def test_comment_text(self):
        c = split_comments(LETTER)
        self.assertTrue(c[0].startswith("We note discrete items"))
        self.assertTrue(c[2].startswith("Please tell us how you selected"))
        self.assertNotIn("We remind you", c[2])

    def test_heading_with_the_next_number_is_replaced_by_the_comment(self):
        text = "1.     Please revise.\n2. Acquisitions\n2.     Please tell us the purchase price.\n3.     Please explain.\n"
        self.assertEqual([c[:6] for c in split_comments(text)], ["Please", "Please", "Please"])

    def test_number_alone_on_its_line(self):
        text = "1.\n       You disclose resources. Please revise.\n2.     We note the wells drilled.\n"
        self.assertEqual(split_comments(text), ["You disclose resources. Please revise.", "We note the wells drilled."])

    def test_no_numbered_comments(self):
        self.assertEqual(count_comments("We have completed our review of your filing.\n"), 0)


if __name__ == "__main__":
    unittest.main()
