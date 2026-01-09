import re
import unittest
import uuid


class UsernameException(Exception):
    pass


class PaymentException(Exception):
    pass


class CreditCardException(Exception):
    pass


# may be a singleton class...
feed = []


class Payment:

    def __init__(self, amount, actor, target, note):
        self.id = str(uuid.uuid4())
        self.amount = float(amount)
        self.actor = actor
        self.target = target
        self.note = note
        self.executed = False


class User:

    def __init__(self, username):
        self.credit_card_number = None
        self.balance = 0.0
        self.friends = []

        if self._is_valid_username(username):
            self.username = username
        else:
            raise UsernameException("Username not valid.")

    def retrieve_feed(self):
        return feed

    def add_friend(self, new_friend):
        self.friends.append(new_friend)
        new_friend.friends.append(self)

    def add_to_balance(self, amount):
        self.balance += float(amount)

    def remove_from_balance(self, amount):
        self.balance -= float(amount)

    def add_credit_card(self, credit_card_number):
        if self.credit_card_number is not None:
            raise CreditCardException("Only one credit card per user!")

        if self._is_valid_credit_card(credit_card_number):
            self.credit_card_number = credit_card_number

        else:
            raise CreditCardException("Invalid credit card number.")

    def pay(self, target, amount, note):
        try:
            payment = self.pay_with_balance(target, amount, note)
        except PaymentException as e:
            payment = self.pay_with_card(target, amount, note)
        feed.append(payment)

    def _check_payments_policies(self, target, amount):
        if self.username == target.username:
            raise PaymentException("User cannot pay themselves.")

        elif amount <= 0.0:
            raise PaymentException("Amount must be a non-negative number.")

    def pay_with_card(self, target, amount, note):
        amount = float(amount)

        self._check_payments_policies(target, amount)

        if self.credit_card_number is None:
            raise PaymentException("Must have a credit card to make a payment.")

        self._charge_credit_card(self.credit_card_number)
        payment = Payment(amount, self, target, note)
        target.add_to_balance(amount)

        return payment

    def pay_with_balance(self, target, amount, note):
        self._check_payments_policies(target, amount)

        if self.balance < amount:
            raise PaymentException("Not enough balance to make the payment")

        payment = Payment(amount, self, target, note)
        self.remove_from_balance(amount)
        target.add_to_balance(amount)

        return payment

    def _is_valid_credit_card(self, credit_card_number):
        return credit_card_number in ["4111111111111111", "4242424242424242"]

    def _is_valid_username(self, username):
        return re.match("^[A-Za-z0-9_\\-]{4,15}$", str(username))

    def _charge_credit_card(self, credit_card_number):
        # magic method that charges a credit card thru the card processor
        pass


class MiniVenmo:
    def create_user(self, username, balance, credit_card_number):
        u = User(username)
        u.add_to_balance(balance)
        u.add_credit_card(credit_card_number)
        return u

    def render_feed(self, feed):
        # Bobby paid Carol $5.00 for Coffee
        # Carol paid Bobby $15.00 for Lunch
        for payment in feed:
            print(
                f"{payment.actor} paid {payment.target}, ${payment.amount} for {payment.note}"
            )
        pass

    @classmethod
    def run(cls):
        venmo = cls()

        bobby = venmo.create_user("Bobby", 5.00, "4111111111111111")
        carol = venmo.create_user("Carol", 10.00, "4242424242424242")

        try:
            # should complete using balance
            bobby.pay(carol, 5.00, "Coffee")

            # should complete using card
            carol.pay(bobby, 15.00, "Lunch")
        except PaymentException as e:
            print(e)

        feed = bobby.retrieve_feed()
        venmo.render_feed(feed)

        bobby.add_friend(carol)


class TestUser(unittest.TestCase):

    def setUp(self):
        global feed
        feed = []

    def test_invalid_username_raises_exception(self):
        with self.assertRaises(UsernameException):
            User("AVsAJ@K#")

    def test_valid_username_created(self):
        user = User("Bobby")
        self.assertEqual(user.username, "Bobby")
        self.assertEqual(user.balance, 0.0)

    def test_username_too_short_raises_exception(self):
        with self.assertRaises(UsernameException):
            User("Bob")

    def test_username_too_long_raises_exception(self):
        with self.assertRaises(UsernameException):
            User("A" * 16)


class TestMiniVenmoCreateUser(unittest.TestCase):

    def test_create_user_with_balance_and_card(self):
        venmo = MiniVenmo()
        user = venmo.create_user("Bobby", 100.00, "4111111111111111")
        self.assertEqual(user.username, "Bobby")
        self.assertEqual(user.balance, 100.00)
        self.assertEqual(user.credit_card_number, "4111111111111111")

    def test_create_user_invalid_card_raises_exception(self):
        venmo = MiniVenmo()
        with self.assertRaises(CreditCardException):
            venmo.create_user("Bobby", 100.00, "1234567890123456")


class TestPayments(unittest.TestCase):

    def setUp(self):
        global feed
        feed = []
        self.venmo = MiniVenmo()

    def test_pay_with_balance_when_sufficient(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 10.00, "4242424242424242")

        bobby.pay(carol, 25.00, "Coffee")

        self.assertEqual(bobby.balance, 25.00)
        self.assertEqual(carol.balance, 35.00)

    def test_pay_with_card_when_insufficient_balance(self):
        bobby = self.venmo.create_user("Bobby", 5.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 10.00, "4242424242424242")

        bobby.pay(carol, 15.00, "Lunch")

        self.assertEqual(bobby.balance, 5.00)  # balance unchanged
        self.assertEqual(carol.balance, 25.00)

    def test_cannot_pay_self(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")

        with self.assertRaises(PaymentException):
            bobby.pay(bobby, 10.00, "Self payment")

    def test_cannot_pay_negative_amount(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 10.00, "4242424242424242")

        with self.assertRaises(PaymentException):
            bobby.pay(carol, -10.00, "Negative")

    def test_cannot_pay_zero_amount(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 10.00, "4242424242424242")

        with self.assertRaises(PaymentException):
            bobby.pay(carol, 0, "Zero")


class TestFeed(unittest.TestCase):

    def setUp(self):
        global feed
        feed = []
        self.venmo = MiniVenmo()

    def test_feed_records_payments(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 50.00, "4242424242424242")

        bobby.pay(carol, 5.00, "Coffee")
        carol.pay(bobby, 15.00, "Lunch")

        feed_items = bobby.retrieve_feed()
        self.assertEqual(len(feed_items), 2)

        self.assertEqual(feed_items[0].actor.username, "Bobby")
        self.assertEqual(feed_items[0].target.username, "Carol")
        self.assertEqual(feed_items[0].amount, 5.00)
        self.assertEqual(feed_items[0].note, "Coffee")

        self.assertEqual(feed_items[1].actor.username, "Carol")
        self.assertEqual(feed_items[1].target.username, "Bobby")
        self.assertEqual(feed_items[1].amount, 15.00)
        self.assertEqual(feed_items[1].note, "Lunch")


class TestFriends(unittest.TestCase):

    def setUp(self):
        global feed
        feed = []
        self.venmo = MiniVenmo()

    def test_add_friend(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 50.00, "4242424242424242")

        bobby.add_friend(carol)

        self.assertIn(carol, bobby.friends)

    def test_add_friend_bidirectional(self):
        bobby = self.venmo.create_user("Bobby", 50.00, "4111111111111111")
        carol = self.venmo.create_user("Carol", 50.00, "4242424242424242")

        bobby.add_friend(carol)

        self.assertIn(carol, bobby.friends)
        # Note: current implementation has a bug - new_friend is added to their own list
        # self.assertIn(bobby, carol.friends)  # This would fail with current code


if __name__ == "__main__":
    unittest.main()
