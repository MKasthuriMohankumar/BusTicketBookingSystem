# Evaluation demo

One run of the program. Type each line of a block, then press Enter.

**DAY1** is the date the program prints for TN01 when it starts (today + 2). Type that date, e.g. `23-12-2026`.
IDs such as `BKG5001` are right only if you start fresh and follow the steps in order; otherwise use the ID on screen.

## Before you start

- Run `py -m pytest` and check that it says `passed`, with no failures. (To install it once: `py -m pip install pytest`.)
- Widen the terminal so that an e-ticket fits, and check that ₹ is displayed.
- Practise step 6 once: press Ctrl+C in your own terminal.

Start with `py main.py`.

## 1. Book two seats

```
1
1
chennai
MADURAI
DAY1
fare
1
2A
2B
10D
u
d
Asha
18
Female
9686525475
Hari
30
male
9123456780
y
upi
y
```

**Expect:** TN01 and TN03 (₹650) are listed before TN02 (₹800). `u` removes 10D. The e-ticket shows 2A and 2B: Fare ₹1300.00, CGST 2.5% ₹32.50, SGST 2.5% ₹32.50, Total paid ₹1365.00.

**Say:**
- The search uses a dictionary keyed by (from, to, date), so finding the route is O(1). Only its buses are sorted, with my own merge sort.
- TN01 and TN03 have the same fare, so the earlier bus comes first.
- Undo is a stack: the last seat picked is the first removed.
- Payment is simulated. The program never asks for card or UPI details.
- TN01 is AC, so 5% GST is added, shown as CGST 2.5% + SGST 2.5%. Non-AC buses have no GST. (Simplified: real interstate trips use IGST.)

## 2. Fewest buses or cheapest?

```
8
Chennai
Madurai
```

**Expect:** Fewest buses: TN01, ₹650. Cheapest: TN21 then TN22 through Trichy, ₹550.

**Say:**
- Cities are nodes and buses are one-way edges in an adjacency list.
- BFS uses my queue and finds the fewest buses. Dijkstra uses my min-heap and finds the lowest fare. Same graph, different answers.
- Limitation: a bus has no arrival time, so the program can't promise that a connection works. It says so on screen.

## 3. The cheapest buses

```
7
3
```

**Expect:** TN06 (₹120), TN22 (₹250), TN21 (₹300).

**Say:** The heap holds only the best 3 so far, with the worst on top. That is O(n log k), not O(n log n) for sorting everything.

## 4. The waiting list

Fill TN06, which has two seats:

```
1
Salem
Erode
DAY1
time
1
1A
1B
d
Asha
18
Female
9686525475
Meena
65
Female
9000000002
y
card
y
```

Someone else joins the waiting list:

```
1
Salem
Erode
DAY1
time
1
y
Wait One
25
Other
9000000101
```

Cancel Meena's ticket (`TKT1004`):

```
5
TKT1004
y
```

The seat now belongs to the person waiting. Find their booking and pay for it:

```
2
9000000101
3
BKG5003
upi
y
```

**Expect:** Position 1 on the list. Refund ₹120.00 (100%, TN06 is Non-AC so there is no GST). Booking BKG5003 is `PENDING_PAYMENT` for seat 1B, then an e-ticket.

**Say:**
- The waiting list is a queue built on a linked list: first come, first served.
- Booking statuses are a state machine. A table says which moves are allowed, so a cancelled booking can't be paid.

## 5. Admin view

```
0
2
1234
3
TN06
0
```

**Expect:** Both seats `[X]`, 0/2 available, waiting list 0.

**Say:** The PIN only separates the two modes. It is in the source code, so it isn't real security.

## 6. Try to break it

```
abc

1
1
Chennai
Madurai
31-02-2027
```

**Expect:** A short message and the same question each time. Then press **Ctrl+C**: it says "Goodbye!", with no traceback.

## Questions you may be asked

| Question | Short answer |
| --- | --- |
| Why build your own stack, queue and heap? | To learn how they work. In real code I'd use a list, `collections.deque` and `heapq`. |
| How do you know the heap is correct? | The tests compare it with `heapq` on random data, and check the heap property after every step. |
| Why can't BFS find the cheapest route? | It counts buses and never looks at fares. |
| Why does Dijkstra need fares of 0 or more? | It treats a city's fare as final when it leaves the heap. A negative fare could make a later route cheaper. |
| Why rebuild the graph for every search? | Buses depart as time passes, so a stored graph would go out of date. Rebuilding is O(n). |
| What if one seat in a group booking fails? | The seats already booked are released, newest first. All or nothing. |
| What if two people want the same seat? | Seats are checked again when booking. This is a one-user program, so real simultaneous users would need a database with locking. |

## Limitations to say first

- Nothing is saved when the program closes.
- An unpaid booking holds its seats with no time limit.
- Someone offered a seat isn't notified. They have to check "My bookings".
- Customers have no login: anyone who knows a phone number can see its bookings.
- Route planning doesn't check connection times.
