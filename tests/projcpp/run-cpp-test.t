// run-cpp-test.t
// Executes C++ subset code through the Cpp_processor communicator and its lexer grammar

_reader := Cpp_processor;

int x = 3;
int sum = 0;

while (x > 0)
{
    sum = sum + x;
    x = x - 1;
}

if (sum == 6)
{
    sum = sum + 10;
}

// Switch back to Language T mood to print results from C++ memory
_reader := Programmer;
say("C++ loop + condition result (expected 16):");
say(sum);
say("Memory address of sum:");
say(sum.addr);

//example 2 
say("");
say("example 2");
say("C++ for-loop factorial 5! (expected 120):");
_reader := Cpp_processor;
int fact = 1;
for (int k = 1; k <= 5; k = k + 1) {
    fact = fact * k;
}
_reader := Programmer;
say(fact);

