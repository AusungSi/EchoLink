/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/17
 * @Time        : 17:50
 * @Description :
 */
package com.ruoyi.system.mapper;

import com.ruoyi.system.domain.AnaReport;
import com.ruoyi.system.domain.AnaTag;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
public interface AnaTagMapper {
    public List<AnaTag> getAllTags();
    public int insertAnaTag(AnaTag anaTag);
    public int deleteAnaTagById(Long id);


}
