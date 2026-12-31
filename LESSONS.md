# What I got wrong testing 256 strategies

The best of my 256 momentum strategies failed all three tests I had set. I still think that answer is fair, but the project had mistakes of its own, and I found the ones below after I had already seen the results.

The biggest was the first test. It asked for 95% confidence that the winner beat the best of 256 lucky guesses. I only worked out later how hard that was to pass: the winner needed an information ratio of 0.89. A strategy with a true ratio of 0.5 would be good, and I estimate it would pass less than 10% of the time. So failing this test says little about whether momentum works. I should have checked that before I wrote the rule.

I also broke one of my own rules. I had said I would report results at five trading costs, but at first four of them were only in the saved files, and the README showed just 0.10%. The missing ones mattered. At 0.05%, the winner's score for 2020 to 2026 goes from just below zero to just above it, which would have passed the third test. The other two tests fail at every cost, so the verdict is the same.

Then there was the price check. It stopped on any daily move above 25%, because a jump that big usually means bad data. But the emerging markets fund, EEM, really did move 23% in one day in 2008, so a slightly bigger crash would have been thrown out as an error. The limit is now 40%, which still catches a missed 2 for 1 stock split.

The strangest one was ties. When two strategies tied for best in the overfitting test, tiny rounding errors in the computer decided which one won, and the result moved between 67.4% and 67.7%. Ties now go to the first strategy on the list.

Next time I would work out how hard each test is to pass before I commit to it, and check the finished README against my own rules line by line.

There is one problem I can't fix. I already knew roughly what markets did after 2020 when I wrote the rules. Only the [live record](LIVE.md) avoids that, and it has just started.
