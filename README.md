This directory contains the Parser of Language T.

The specification of Language T can be found at: https://doi.org/10.5281/zenodo.24925418

Language T is developed as part of the Theory of Meaningful Information (TMI). A short description of TMI is available at: https://doi.org/10.5281/zenodo.24583375

Requirements and Status:
The parser is written in Python on Windows. It has not been tested on Linux yet.

HOW TO TEST

1. Download the last release and unzip it.

2. Open a command prompt (cmd) and change the directory to tparser.

3. Inside, there are two test subdirectories:

    proj1: Contains different examples covering the complete grammar of T.

    projcpp: Specifies the C++ innate processor, including its grammar and basic types.

4. Run the parser by passing the test directory as a parameter (e.g., python main.py test proj1).
