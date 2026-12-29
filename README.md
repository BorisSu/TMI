This directory contains the parser and runner of Language T, which is developed as the part of the Theory of Meaningful Information (TMI).The parser is the part of the AI based translation systrem, which translates arbitrary English texts into **T** and performs a **blind back-translation** into English to verify semantic fidelity. If any meaning is lost or altered, the cycle repeats until the texts are semantically equivalent. Tested domains include news, legal texts, biology, mathematics, and physics (250 to 3,600 characters).

### To try the AI translation system:

1. download `file T-system.py`.
2. Open a chat with an AI assistant and ask it to read this file.
3. Once loaded, give to AI assistant any English text to translate and inspect the resulting **T** code and blind back-translation.

### Local Installation of the Parser and runner

1. Place `T-system.py` in an empty directory and run command `python T-system.py`
   
2. Navigate into the extracted parser folder (`cd Tparser`).
   The folder contains three test suites:

   * **`proj1`:** Examples covering the complete grammar of **T**.
   * **`projcpp`:** Specification of the C++ processor, including its grammar and basic types.
   * **`traslationExamples`:** Verified natural-language translation benchmarks.

4. Run the parser on any test directory e.g.,: `python main.py proj1`

5. Runner can run with the switch – run e.,:  `python main.py projcpp. --run`. It   also can be invoked over file `tmi_api.py`  

  ### References

* **Language T Specification:** https\://doi.org/10.5281/zenodo.24925418
* **Theory of Meaningful Information (in brief):** https\://doi.org/10.5281/zenodo.24583375
* **Theory of Meaningful Information (complete):** https\://www\.generalinformationtheory.com/

