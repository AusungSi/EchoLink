/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/17
 * @Time        : 17:54
 * @Description :
 */
package com.ruoyi.system.service;

import com.ruoyi.system.domain.AnaTag;

import java.util.List;

public interface AnaTagService {
    List<AnaTag> getAllTags();

    int insertAnaTag(AnaTag anaTag);

    int deleteAnaTagById(Long id);

}
