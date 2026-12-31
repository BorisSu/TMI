// libs/demo_math.t
// Global library module accessible via `using me.libs.demo_math;` or `using libs.demo_math;`

proc add_and_scale(int a, int b, int factor)
{
    int total = (a + b) * factor;
    say("add_and_scale result:");
    say(total);
    => total;
};

proc check_threshold(int val, int limit)
{
    if (val > limit)
    {
        => 1;
    };
    => 0;
};
