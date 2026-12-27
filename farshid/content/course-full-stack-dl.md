---
layout: farshid_default
title: "Full Stack Deep Learning"
permalink: /notes/courses/full-stack-dl/
description: "Full Stack Deep Learning course notes covering ML production from data to deployment."
---

[Full Stack Deep Learning](https://fullstackdeeplearning.com/) [course](https://en.wikipedia.org/wiki/Course_%28education%29) notes covering ML production from data to deployment.

# Full Stack Deep Learning

Full Stack Deep Learning (fullstackdeeplearning.com) — Notes for week 1 to week 12 (2021)

Reference: [https://fullstackdeeplearning.com/spring2021](https://fullstackdeeplearning.com/spring2021)

## [Underfitting](https://en.wikipedia.org/wiki/Overfitting) vs [Overfitting](https://scikit-learn.org/stable/auto_examples/model_selection/plot_underfitting_overfitting.html)

**Underfitting (reducing bias):**
- Bigger model
- Reduce [regularization](https://en.wikipedia.org/wiki/Regularization_%28mathematics%29)
- Error analysis
- Different model architecture
- Tune hyper-parameters
- Add features

**Overfitting (reducing variance):**
- Add more training data
- Add normalization ([batch norm](https://en.wikipedia.org/wiki/Batch_normalization), [layer norm](https://www.tensorflow.org/api_docs/python/tf/keras/layers/BatchNormalization))
- Add [data augmentation](https://en.wikipedia.org/wiki/Data_augmentation) ([official](https://keras.io/api/layers/preprocessing_layers/))
- Increase [regularization](https://scikit-learn.org/stable/modules/linear_model.html) (dropout, L2, weight decay)
- Error analysis
- Choose different model architecture
- Tune hyper-parameters
- Early stopping
- Remove features
- Reduce model size

#StackDeepLearning #computervision #AI #deeplearning