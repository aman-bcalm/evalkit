This program books meeting rooms for one day and prints the schedule. main.py is the starting point, and it uses the files in the rooms folder.

main(requests) takes a list of text requests such as "blue 9:00 10:30 Ana": a room, a start time, an end time and a name. Times use the 24-hour clock.

- Requests are handled in the order given. A request is refused if it overlaps any booking already accepted for the same room. A booking may start at the exact time another one ends.
- The schedule lists rooms in alphabetical order, and each room's bookings by start time. Times are printed with two-digit minutes and no leading zero on the hour, such as 9:05.
- Each room's line shows its total booked time, such as "blue (2h 5m)".
- Refused requests are listed at the end, in the order given, or "none" if there are none.

Keep the existing file names, function names and schedule layout.
