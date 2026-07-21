
"""
中文称谓计算器

根据输入的家庭成员关系列表计算对应的中文称谓。
支持的关系类型: 'father', 'mother', 'bigbrother', 'smallbrother', 
               'bigsister', 'smallsister', 'son', 'daughter', 'spouse'

关系列表长度处理:
- 1-4的列表返回具体称谓
- 超过4的列表判断是否为直系关系
  - 直系关系：全部为father/mother或son/daughter的关系列表
  - 非直系关系：返回"亲戚"

称谓优化:
- 使用通俗易懂的称谓，如"哥哥的岳父"而非"姻祖父"
- 继子女关系用注释标注（如"儿子(继)"）
- 表堂兄弟姐妹区分：父亲的兄弟的子女为堂亲，其他为表亲
"""
def calculate_kinship(relation_list, my_userinfo, to_userinfo):
    """
    根据输入的家庭成员关系列表计算对应的称谓
    
    Args:
        relation_list (list): 家庭成员关系列表，元素只能是'father', 'mother', 'bigbrother', 'smallbrother', 
                             'bigsister', 'smallsister', 'son', 'daughter', 'spouse'
    
    Returns:
        str: 计算得到的称谓
    
    Raises:
        ValueError: 如果输入列表为空或包含无效的关系类型
    """

    # 对比年龄
    Age_comparison=0
    try:
        my_brithday_year = my_userinfo.get('birthday','')
        to_brithday_year = to_userinfo.get('birthday','')
        if my_brithday_year >= to_brithday_year:
            Age_comparison = 1 # 我比对方小
        else:
            Age_comparison = 0 # 我比对方大
    except:
        Age_comparison = 0


    # 辅助函数：将英文关系转换为中文名称
    def _get_relation_name(relation):
        relation_names = {
            'father': '父亲',
            'mother': '母亲',
            'bigbrother': '哥哥',
            'smallbrother': '弟弟',
            'bigsister': '姐姐',
            'smallsister': '妹妹',
            'son': '儿子',
            'daughter': '女儿',
            'spouse': '伴侣'
        }
        return relation_names.get(relation, relation)
    
    # 验证输入
    valid_relations = {'father', 'mother', 'bigbrother', 'smallbrother', 'bigsister', 'smallsister', 
                       'son', 'daughter', 'spouse'}
    if not relation_list:
        raise ValueError("输入列表不能为空")
    
    for relation in relation_list:
        if relation not in valid_relations:
            raise ValueError(f"无效的关系类型: {relation}。有效类型包括: {', '.join(valid_relations)}")
    
    length = len(relation_list)
    
    # 基础关系映射（长度为1）
    base_map = {
        'father': '父亲',
        'mother': '母亲',
        'bigbrother': '哥哥',
        'smallbrother': '弟弟',
        'bigsister': '姐姐',
        'smallsister': '妹妹',
        'spouse': '伴侣',
        'son': '儿子',
        'daughter': '女儿'
    }
    
    # 长度为1的情况
    if length == 1:
        return base_map[relation_list[0]]
    
    # 长度为2的关系映射
    level2_maps = {
        # 父亲的亲属
        'father': {
            'father': '爷爷',
            'mother': '奶奶',
            'bigbrother': '伯父',
            'smallbrother': '叔父',
            'bigsister': '姑妈',
            'smallsister': '姑姑',
            #'spouse': '母亲', 重复
            #'son': '兄弟', 重复
            #'daughter': '姐妹' 重复
        },
        # 母亲的亲属
        'mother': {
            'father': '外公',
            'mother': '外婆',
            'bigbrother': '舅舅',
            'smallbrother': '舅舅',
            'bigsister': '姨妈',
            'smallsister': '小姨',
            #'spouse': '父亲', 重复
            #'son': '兄弟', 重复
            #'daughter': '姐妹' 重复
        },
        # 哥哥的亲属
        'bigbrother': {
            'spouse': '嫂子',
            'son': '侄子',
            'daughter': '侄女'
        },
        # 弟弟的亲属
        'smallbrother': {
            'spouse': '弟媳',
            'son': '侄子',
            'daughter': '侄女'
        },
        # 姐姐的亲属
        'bigsister': {
            'spouse': '姐夫',
            'son': '外甥',
            'daughter': '外甥女'
        },
        # 妹妹的亲属
        'smallsister': {
            'spouse': '妹夫',
            'son': '外甥',
            'daughter': '外甥女'
        },
        # 儿子的亲属
        'son': {
            'spouse': '儿媳',
            'son': '孙子',
            'daughter': '孙女'
        },
        # 女儿的亲属
        'daughter': {
            'spouse': '女婿',
            'son': '外孙',
            'daughter': '外孙女'
        }
    } 

    man_spouse = {
            'father': '岳父',
            'mother': '岳母',
            'bigbrother': '对象的哥哥',
            'smallbrother': '对象的弟弟',
            'bigsister': '对象的姐姐',
            'smallsister': '对象的妹妹',
            'son': '儿子',
            'daughter': '女儿'
    }

    woman_spouse = {
            'father': '公公',
            'mother': '婆婆',
            'bigbrother': '对象的哥哥',
            'smallbrother': '对象的弟弟',
            'bigsister': '对象的姐姐',
            'smallsister': '对象的妹妹',
            'son': '儿子',
            'daughter': '女儿'
    }
    print(my_userinfo)
    print(to_userinfo)
    if my_userinfo.get('gender_index',0) == 0:
        level2_maps['spouse'] = man_spouse
    else:
        level2_maps['spouse'] = woman_spouse

    # 长度为2的情况
    if length == 2:
        rel1, rel2 = relation_list
        if rel2 in level2_maps.get(rel1, {}):
            return level2_maps[rel1][rel2]
        else:
            # 默认返回"X的Y"格式
            return f"{_get_relation_name(rel1)}的{_get_relation_name(rel2)}"
    
    # 长度为3的关系映射
    level3_maps = {
        # 配偶的亲属
        'spouse': {
            'father': {
                'father': '爷爷',
                'mother': '奶奶'
            },
            'mother': {
                'father': '爷爷',
                'mother': '奶奶'
            },
            'bigbrother': {
                'son': '侄子',
                'daughter': '侄女'
            },
            'smallbrother': {
                'son': '侄子',
                'daughter': '侄女'
            },
            'bigsister': {
                'son': '侄子',
                'daughter': '侄女'
            },
            'smallsister': {
                'son': '侄子',
                'daughter': '侄女'
            }
        },
        # 父亲的亲属
        'father': {
            'bigbrother': {
                'son': '堂',
                'daughter': '堂'
            },
            'smallbrother': {
                'son': '堂',
                'daughter': '堂'
            },
            'bigsister': {
                'son': '表',
                'daughter': '表'
            },
            'smallsister': {
                'son': '表',
                'daughter': '表'
            },
            'father': {
                'father': '曾祖父',
                'mother': '曾祖母'
            },
            'mother': {
                'father': '外曾祖父',
                'mother': '外曾祖母'
            }
        },




        # 母亲的亲属
        'mother': {
            'bigbrother': {
                'son': '表',
                'daughter': '表'
            },
            'smallbrother': {
                'son': '表',
                'daughter': '表'
            },
            'bigsister': {
                'son': '表',
                'daughter': '表'
            },
            'smallsister': {
                'son': '表',
                'daughter': '表'
            },
            'father': {
                'father': '外曾祖父',
                'mother': '外曾祖母'
            },
            'mother': {
                'father': '外曾祖父',
                'mother': '外曾祖母'
            }
        },
        # 哥哥的亲属
        'bigbrother': {
            'spouse': {
                'father': '哥哥的岳父',
                'mother': '哥哥的岳母',
                'bigbrother': '哥哥的大舅子',
                'smallbrother': '哥哥的小舅子',
                'bigsister': '哥哥的大姨',
                'smallsister': '哥哥的小姨'
            },
            'son': {
                'son': '侄孙',
                'daughter': '侄孙女'
            },
            'daughter': {
                'son': '侄孙',
                'daughter': '侄孙女'
            }
        },
        # 弟弟的亲属
        'smallbrother': {
            'spouse': {
                'father': '弟弟的岳父',
                'mother': '弟弟的岳母',
                'bigbrother': '弟弟的大舅子',
                'smallbrother': '弟弟的小舅子',
                'bigsister': '弟弟的大姨',
                'smallsister': '弟弟的小姨'
            },
            'son': {
                'son': '侄孙',
                'daughter': '侄女'
            },
            'daughter': {
                'son': '侄孙',
                'daughter': '侄孙女'
            }
        },
        # 姐姐的亲属
        'bigsister': {
            'spouse': {
                'father': '姐姐的公公',
                'mother': '姐姐的婆婆',
                'bigbrother': '姐姐的大伯',
                'smallbrother': '姐姐的小叔',
                'bigsister': '姐姐的大姑',
                'smallsister': '姐姐的小姑'
            },
            'son': {
                'son': '甥孙',
                'daughter': '甥女'
            },
            'daughter': {
                'son': '甥孙',
                'daughter': '甥孙女'
            }
        },
        # 妹妹的亲属
        'smallsister': {
            'spouse': {
                'father': '妹妹的公公',
                'mother': '妹妹的婆婆',
                'bigbrother': '妹妹的大伯',
                'smallbrother': '妹妹的小叔',
                'bigsister': '妹妹的大姑',
                'smallsister': '妹妹的小姑'
            },
            'son': {
                'son': '甥孙',
                'daughter': '甥女'
            },
            'daughter': {
                'son': '甥孙',
                'daughter': '甥孙女'
            }
        },
        # 儿子的亲属
        'son': {
            'spouse': {
                'father': '亲家公',
                'mother': '亲家母',
                'bigbrother': '儿媳妇的哥哥',
                'smallbrother': '儿媳妇的弟弟',
                'bigsister': '儿媳妇的姐姐',
                'smallsister': '儿媳妇的妹妹'
            },
            'son': {
                'son': '曾孙',
                'daughter': '曾孙女'
            },
            'daughter': {
                'son': '外曾孙',
                'daughter': '外曾孙女'
            }
        },
        # 女儿的亲属
        'daughter': {
            'spouse': {
                'father': '亲家公',
                'mother': '亲家母',
                'bigbrother': '女婿的哥哥',
                'smallbrother': '女婿的弟弟',
                'bigsister': '女婿的姐姐',
                'smallsister': '女婿的妹妹'
            },
            'son': {
                'son': '外曾孙',
                'daughter': '外曾孙女'
            },
            'daughter': {
                'son': '外曾孙',
                'daughter': '外曾孙女'
            }
        }
    }


    if Age_comparison == 1:
        level3_maps['father']['bigbrother']['son'] = '堂哥'
        level3_maps['father']['bigbrother']['daughter'] = '堂姐'
        level3_maps['father']['smallbrother']['son'] = '堂哥'
        level3_maps['father']['smallbrother']['daughter'] = '堂哥'
        level3_maps['father']['bigsister']['son']= '表哥'
        level3_maps['father']['bigsister']['daughter']='表姐'
        level3_maps['father']['smallsister']['son']='表哥'
        level3_maps['father']['smallsister']['daughter']='表姐'

        level3_maps['mother']['bigbrother']['son'] = '表哥'
        level3_maps['mother']['bigbrother']['daughter'] = '表姐'
        level3_maps['mother']['smallbrother']['son'] = '表哥'
        level3_maps['mother']['smallbrother']['daughter'] = '表姐'
        level3_maps['mother']['bigsister']['son']='表哥'
        level3_maps['mother']['bigsister']['daughter']='表姐'
        level3_maps['mother']['smallsister']['son']='表哥'
        level3_maps['mother']['smallsister']['daughter']='表姐'

    if Age_comparison == 0:
        level3_maps['father']['bigbrother']['son'] = '堂第'
        level3_maps['father']['bigbrother']['daughter'] = '堂妹'
        level3_maps['father']['smallbrother']['son'] = '堂第'
        level3_maps['father']['smallbrother']['daughter'] = '堂妹'
        level3_maps['father']['bigsister']['son']= '表第'
        level3_maps['father']['bigsister']['daughter']='表妹'
        level3_maps['father']['smallsister']['son']='表第'
        level3_maps['father']['smallsister']['daughter']='表妹'

        level3_maps['mother']['bigbrother']['son'] = '表第'
        level3_maps['mother']['bigbrother']['daughter'] = '表妹'
        level3_maps['mother']['smallbrother']['son'] = '表第'
        level3_maps['mother']['smallbrother']['daughter'] = '表妹'
        level3_maps['mother']['bigsister']['son']='表第'
        level3_maps['mother']['bigsister']['daughter']='表妹'
        level3_maps['mother']['smallsister']['son']='表第'
        level3_maps['mother']['smallsister']['daughter']='表妹'



    
    # 长度为3的情况
    if length == 3:
        rel1, rel2, rel3 = relation_list
        if rel1 in level3_maps and rel2 in level3_maps[rel1] and rel3 in level3_maps[rel1][rel2]:
            return level3_maps[rel1][rel2][rel3]
        else:
            # 默认返回"X的Y的Z"格式
            return f"{_get_relation_name(rel1)}的{_get_relation_name(rel2)}的{_get_relation_name(rel3)}"
    
    # 长度为4的关系映射
    level4_maps = {
        # 父亲的亲属
        'father': {
            'bigbrother': {
                'son': {
                    'son': '堂侄',
                    'daughter': '堂侄女'
                },
                'daughter': {
                    'son': '堂侄',
                    'daughter': '堂侄女'
                }
            },
            'smallbrother': {
                'son': {
                    'son': '堂侄',
                    'daughter': '堂侄女'
                },
                'daughter': {
                    'son': '堂侄',
                    'daughter': '堂侄女'
                }
            },
            'bigsister': {
                'son': {
                    'son': '表侄',
                    'daughter': '表侄女'
                },
                'daughter': {
                    'son': '表侄',
                    'daughter': '表侄女'
                }
            },
            'smallsister': {
                'son': {
                    'son': '表侄',
                    'daughter': '表侄女'
                },
                'daughter': {
                    'son': '表侄',
                    'daughter': '表侄女'
                }
            }
        },
        # 母亲的亲属
        'mother': {
            'bigbrother': {
                'son': {
                    'son': '表侄',
                    'daughter': '表侄女'
                },
                'daughter': {
                    'son': '表侄',
                    'daughter': '表侄女'
                }
            },
            'smallbrother': {
                'son': {
                    'son': '表侄',
                    'daughter': '表侄女'
                },
                'daughter': {
                    'son': '表侄',
                    'daughter': '表侄女'
                }
            },
            'bigsister': {
                'son': {
                    'son': '表侄',
                    'daughter': '表侄女'
                },
                'daughter': {
                    'son': '表侄',
                    'daughter': '表侄女'
                }
            },
            'smallsister': {
                'son': {
                    'son': '表侄',
                    'daughter': '表侄女'
                },
                'daughter': {
                    'son': '表侄',
                    'daughter': '表侄女'
                }
            }
        },
        # 配偶的亲属
        'spouse': {
            'father': {
                'father': {
                    'father': '高公公',
                    'mother': '高婆婆'
                },
                'mother': {
                    'father': '外高公公',
                    'mother': '外高婆婆'
                }
            },
            'mother': {
                'father': {
                    'father': '外高公公',
                    'mother': '外高婆婆'
                },
                'mother': {
                    'father': '外高公公',
                    'mother': '外高婆婆'
                }
            },
            'bigbrother': {
                'son': {
                    'son': '侄孙',
                    'daughter': '侄孙女'
                },
                'daughter': {
                    'son': '侄孙',
                    'daughter': '侄孙'
                }
            },
            'smallbrother': {
                'son': {
                    'son': '侄孙',
                    'daughter': '侄孙女'
                },
                'daughter': {
                    'son': '侄孙',
                    'daughter': '侄孙女'
                }
            },
            'bigsister': {
                'son': {
                    'son': '甥孙',
                    'daughter': '甥孙女'
                },
                'daughter': {
                    'son': '甥孙',
                    'daughter': '甥孙女'
                }
            },
            'smallsister': {
                'son': {
                    'son': '甥孙',
                    'daughter': '甥孙女'
                },
                'daughter': {
                    'son': '甥孙',
                    'daughter': '甥孙女'
                }
            }
        }
    }
    
    # 长度为4的情况
    if length == 4:
        rel1, rel2, rel3, rel4 = relation_list
        
        # 先检查是否有直接映射
        try:
            if rel4 in level4_maps[rel1][rel2][rel3]:
                return level4_maps[rel1][rel2][rel3][rel4]
        except KeyError:
            pass
        
        # 检查是否为直系祖先
        is_ancestor_line = all(rel in ['father', 'mother'] for rel in relation_list)
        if is_ancestor_line:
            father_count = relation_list.count('father')
            mother_count = relation_list.count('mother')
            
            if mother_count == 0 and father_count == 4:
                return '高祖父'
            elif relation_list[0] == 'mother':
                return '外高祖父/外高祖母'
            else:
                return '高祖父/高祖母'
        
        # 检查是否为直系后代
        is_descendant_line = all(rel in ['son', 'daughter'] for rel in relation_list)
        if is_descendant_line:
            son_count = relation_list.count('son')
            daughter_count = relation_list.count('daughter')
            
            if daughter_count == 0 and son_count == 4:
                return '玄孙'
            else:
                return '玄孙/玄孙女'
        
        # 4 层关系如果没有明确称谓，则不显示冗长链式文案。
        return ''
    
    # 处理长度超过4的情况
    if length > 4:
        # 判断是否为直系关系
        is_ancestor_line = all(rel in ['father', 'mother'] for rel in relation_list)
        is_descendant_line = all(rel in ['son', 'daughter'] for rel in relation_list)
        
        if is_ancestor_line:
            return '曾祖父'
        elif is_descendant_line:
            return '曾孙'
        else:
            # 非直系关系，返回简化链式表达
            #relation_names = [_get_relation_name(rel) for rel in relation_list]
            #return '的'.join(relation_names)
            return ''

    # 如果没有匹配到任何情况
    #relation_names = [_get_relation_name(rel) for rel in relation_list]
    #return '的'.join(relation_names)
    return ''

def is_direct_lineage(relation_list):
    """
    判断关系列表是否为直系关系
    
    Args:
        relation_list (list): 家庭成员关系列表
    
    Returns:
        bool: 如果是直系关系返回True，否则返回False
    """
    if not relation_list:
        return False
    
    # 直系关系只能全部是祖先（father/mother）或全部是后代（son/daughter）
    all_ancestors = all(rel in ['father', 'mother'] for rel in relation_list)
    all_descendants = all(rel in ['son', 'daughter'] for rel in relation_list)
    
    return all_ancestors or all_descendants
