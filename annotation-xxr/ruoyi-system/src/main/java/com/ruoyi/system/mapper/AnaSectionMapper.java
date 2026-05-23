package com.ruoyi.system.mapper;

import java.util.List;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.ruoyi.system.domain.AnaSection;
import com.ruoyi.system.domain.dto.AnaSectionSqlCon;
import org.springframework.stereotype.Component;


@Component
public interface AnaSectionMapper extends BaseMapper<AnaSection>
{
    /**
     * 查询切片
     * 
     * @param id 切片主键
     * @return 切片
     */
    public AnaSection selectAnaSectionById(Long id);

    /**
     * 查询切片列表
     * 
     * @param anaSection 切片
     * @return 切片集合
     */
    public List<AnaSection> selectAnaSectionList(AnaSection anaSection);

    /**
     * 新增切片
     * 
     * @param anaSection 切片
     * @return 结果
     */
    public int insertAnaSection(AnaSection anaSection);

    /**
     * 修改切片
     * 
     * @param anaSection 切片
     * @return 结果
     */
    public int updateAnaSection(AnaSection anaSection);

    /**
     * 删除切片
     * 
     * @param id 切片主键
     * @return 结果
     */
    public int deleteAnaSectionById(Long id);

    /**
     * 批量删除切片
     * 
     * @param ids 需要删除的数据主键集合
     * @return 结果
     */
    public int deleteAnaSectionByIds(Long[] ids);

    int insertAnaSectionByDataset(AnaSection anaSection);

    int deleteAnaSectionByDatasetAndUrl(AnaSection anaSection);

    int deleteAnaSectionByDatasetAndUrls(AnaSectionSqlCon anaSectionSqlCon);

}
